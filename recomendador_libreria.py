from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import numpy as np
import pandas as pd


def cargar_goodbooks(
    top_libros=300,
    min_rating=4,
    max_libros_carrito=15,
    max_transacciones=5000,
    seed=42,
):
    carpeta_actual = Path(__file__).resolve().parent
    ruta_books = carpeta_actual / "books.csv"
    ruta_ratings = carpeta_actual / "ratings.csv"

    url_base = "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master"
    origen_books = ruta_books if ruta_books.exists() else f"{url_base}/books.csv"
    origen_ratings = ruta_ratings if ruta_ratings.exists() else f"{url_base}/ratings.csv"

    books = pd.read_csv(
        origen_books,
        usecols=["book_id", "title", "authors", "average_rating", "image_url"],
    )
    books["title"] = books["title"].str.strip()
    books = books.drop_duplicates(subset=["title"])

    ratings = pd.read_csv(origen_ratings, usecols=["user_id", "book_id", "rating"])
    ratings_positivos = ratings[ratings["rating"] >= min_rating]

    libros_top_ids = ratings_positivos["book_id"].value_counts().head(top_libros).index
    df_merged = ratings_positivos[
        ratings_positivos["book_id"].isin(libros_top_ids)
    ].merge(books, on="book_id", how="inner")

    carritos_series = df_merged.groupby("user_id")["title"].apply(
        lambda titulos: sorted(set(titulos))
    )
    carritos_validos = carritos_series[
        carritos_series.apply(lambda c: 2 <= len(c) <= max_libros_carrito)
    ]

    if len(carritos_validos) > max_transacciones:
        carritos_validos = carritos_validos.sample(n=max_transacciones, random_state=seed)

    df_compras = pd.DataFrame({
        "ID_Compra": [f"U{uid}" for uid in carritos_validos.index],
        "Libros": carritos_validos.values,
    }).reset_index(drop=True)

    catalogo = sorted({libro for carrito in df_compras["Libros"] for libro in carrito})
    meta_libros = (
        books[books["title"].isin(catalogo)].set_index("title").to_dict(orient="index")
    )
    return df_compras, catalogo, meta_libros


def construir_modelo(df_compras, meta_libros, min_soporte=0.01, min_confianza=0.25):
    """Entrena el motor y devuelve estructuras optimizadas para consulta rápida."""
    df_shuffled = df_compras.sample(frac=1, random_state=42).reset_index(drop=True)
    corte = int(len(df_shuffled) * 0.80)
    train_libros = df_shuffled["Libros"].iloc[:corte]
    test_libros = df_shuffled["Libros"].iloc[corte:]

    n_total = len(train_libros)
    conteo_ind = Counter()
    conteo_pares = Counter()

    for carrito in train_libros:
        for libro in carrito:
            conteo_ind[libro] += 1
        for a, b in combinations(carrito, 2):  # Ya vienen ordenados desde cargar_goodbooks
            conteo_pares[(a, b)] += 1

    # Diccionario O(1): antecedente -> lista de reglas salientes
    indice_reglas = defaultdict(list)
    reglas_lista = []

    for (a, b), freq_ab in conteo_pares.items():
        soporte_ab = freq_ab / n_total
        if soporte_ab < min_soporte:
            continue

        sup_a, sup_b = conteo_ind[a] / n_total, conteo_ind[b] / n_total

        for ant, cons, s_ant, s_cons in [(a, b, sup_a, sup_b), (b, a, sup_b, sup_a)]:
            conf = soporte_ab / s_ant
            lift = conf / s_cons
            if conf >= min_confianza and lift > 1.0:
                regla = {
                    "Si_Compra": ant,
                    "Recomendar": cons,
                    "Confianza (%)": round(conf * 100, 1),
                    "Lift": round(lift, 2),
                }
                indice_reglas[ant].append(regla)
                reglas_lista.append(regla)

    # Pre-agrupamos libros por autor para respaldo instantáneo O(1)
    indice_autores = defaultdict(list)
    for titulo, info in meta_libros.items():
        indice_autores[info["authors"]].append(titulo)

    populares = [libro for libro, _ in conteo_ind.most_common()]

    return {
        "indice_reglas": dict(indice_reglas),
        "indice_autores": dict(indice_autores),
        "populares": populares,
        "reglas_df": pd.DataFrame(reglas_lista),
        "test_libros": test_libros,
    }


def recomendar_libros(carrito_actual, modelo, meta_libros, top_n=3):
    """Consulta O(1) sobre el carrito actual + respaldo por autor y popularidad."""
    carrito_set = set(carrito_actual)
    indice_reglas = modelo["indice_reglas"]
    sugerencias = {}

    for libro in carrito_actual:
        for regla in indice_reglas.get(libro, []):
            cand = regla["Recomendar"]
            if cand in carrito_set:
                continue

            if cand not in sugerencias:
                sugerencias[cand] = {
                    "Libro Sugerido": cand,
                    "Motivos": [libro],
                    "Score": regla["Lift"],
                    "Confianza (%)": regla["Confianza (%)"],
                    "Lift": regla["Lift"],
                    "Tipo": "Regla de Asociación",
                }
            else:
                sugerencias[cand]["Motivos"].append(libro)
                sugerencias[cand]["Score"] += regla["Lift"] * 0.5
                sugerencias[cand]["Lift"] = max(sugerencias[cand]["Lift"], regla["Lift"])
                sugerencias[cand]["Confianza (%)"] = max(
                    sugerencias[cand]["Confianza (%)"], regla["Confianza (%)"]
                )

    resultado = sorted(sugerencias.values(), key=lambda x: x["Score"], reverse=True)
    for item in resultado:
        unicos = list(dict.fromkeys(item["Motivos"]))
        item["Motivo"] = (
            f"Combina con {len(unicos)} libros de tu carrito"
            if len(unicos) > 1
            else f"Quienes llevan '{unicos[0]}' también lo eligen"
        )

    # Respaldo O(1) por autor y popularidad
    if len(resultado) < top_n and carrito_actual:
        elegidos = carrito_set | {x["Libro Sugerido"] for x in resultado}
        for libro in carrito_actual:
            autor = meta_libros.get(libro, {}).get("authors")
            for cand in modelo["indice_autores"].get(autor, []):
                if cand not in elegidos:
                    resultado.append({
                        "Libro Sugerido": cand,
                        "Motivo": f"Mismo autor ({autor})",
                        "Confianza (%)": None,
                        "Lift": 1.0,
                        "Tipo": "Afinidad de Autor",
                    })
                    elegidos.add(cand)
                    if len(resultado) >= top_n:
                        break
            if len(resultado) >= top_n:
                break

    if len(resultado) < top_n:
        elegidos = carrito_set | {x["Libro Sugerido"] for x in resultado}
        for cand in modelo["populares"]:
            if cand not in elegidos:
                resultado.append({
                    "Libro Sugerido": cand,
                    "Motivo": "Tendencia en la librería",
                    "Confianza (%)": None,
                    "Lift": 1.0,
                    "Tipo": "Popularidad",
                })
                elegidos.add(cand)
                if len(resultado) >= top_n:
                    break

    return resultado[:top_n]


# Solo se ejecuta si corres este archivo directamente en consola (no desde app.py)
if __name__ == "__main__":
    df_c, cat, meta = cargar_goodbooks()
    mod = construir_modelo(df_c, meta)
    print(f"Catálogo: {len(cat)} | Reglas: {len(mod['reglas_df'])}")
    print(recomendar_libros([mod["populares"][0]], mod, meta))