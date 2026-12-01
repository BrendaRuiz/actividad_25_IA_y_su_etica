import streamlit as st
from recomendador_libreria import cargar_goodbooks, construir_modelo, recomendar_libros

st.set_page_config(page_title="Librería Online - Recomendador", layout="wide")


@st.cache_resource
def inicializar_sistema():
    df_compras, catalogo, meta_libros = cargar_goodbooks()
    modelo = construir_modelo(df_compras, meta_libros)
    return catalogo, meta_libros, modelo


catalogo, meta_libros, modelo = inicializar_sistema()

if "carrito_libros" not in st.session_state:
    st.session_state["carrito_libros"] = [modelo["populares"][0]]


def agregar_al_carrito(titulo):
    if titulo not in st.session_state["carrito_libros"]:
        st.session_state["carrito_libros"].append(titulo)


def quitar_del_carrito(titulo):
    if titulo in st.session_state["carrito_libros"]:
        st.session_state["carrito_libros"].remove(titulo)


st.title("📚 Librería Online — Recomendador Inteligente de Carrito")
st.divider()

col_carrito, col_recs = st.columns([1.1, 1.4], gap="large")

with col_carrito:
    st.subheader("🛒 Tu carrito actual")
    st.multiselect(
        "Busca y agrega libros al carrito:",
        options=catalogo,
        key="carrito_libros",
        placeholder="Escribe el título de un libro...",
    )

    carrito_actual = st.session_state["carrito_libros"]

    if not carrito_actual:
        st.info("Tu carrito está vacío. Selecciona un libro arriba para recibir sugerencias.")
    else:
        st.caption(f"Artículos en tu carrito: **{len(carrito_actual)}**")
        for libro in carrito_actual:
            info = meta_libros.get(libro, {})
            with st.container(border=True):
                c_img, c_txt, c_btn = st.columns([1, 3.5, 1])
                with c_img:
                    if info.get("image_url"):
                        st.image(info["image_url"], width=55)
                with c_txt:
                    st.markdown(f"**{libro}**")
                    st.caption(
                        f"{info.get('authors', 'Autor desconocido')} · ⭐ {info.get('average_rating', '-')}"
                    )
                with c_btn:
                    st.button(
                        "✕",
                        key=f"del_{libro}",
                        help="Quitar del carrito",
                        on_click=quitar_del_carrito,
                        args=(libro,),
                    )

with col_recs:
    st.subheader("✨ Recomendados según tu carrito actual")
    if not carrito_actual:
        st.write("Cuando agregues libros, aquí aparecerán sugerencias personalizadas.")
    else:
        sugerencias = recomendar_libros(carrito_actual, modelo, meta_libros, top_n=3)

        for idx, fila in enumerate(sugerencias):
            titulo_sug = fila["Libro Sugerido"]
            info = meta_libros.get(titulo_sug, {})

            with st.container(border=True):
                c_img, c_info, c_accion = st.columns([1, 3.5, 1.5])
                with c_img:
                    if info.get("image_url"):
                        st.image(info["image_url"], width=70)
                with c_info:
                    st.markdown(f"**{titulo_sug}**")
                    st.caption(
                        f"{info.get('authors', '')} · ⭐ {info.get('average_rating', '-')}"
                    )
                    st.markdown(f"💡 *{fila['Motivo']}*")
                    if fila["Tipo"] == "Regla de Asociación":
                        st.caption(
                            f"Afinidad: **{fila['Lift']}x más probable** · Confianza: {fila['Confianza (%)']}%"
                        )
                    else:
                        st.caption(f"Sugerencia por: {fila['Tipo']}")
                with c_accion:
                    st.write("")
                    st.button(
                        "➕ Añadir",
                        key=f"add_{titulo_sug}_{idx}",
                        type="primary",
                        use_container_width=True,
                        on_click=agregar_al_carrito,
                        args=(titulo_sug,),
                    )