# Recomendador de libros para una librería online

Este proyecto construye un recomendador de libros basado en reglas de asociación y lo presenta en una aplicación interactiva de Streamlit. El modelo aprende de calificaciones positivas del conjunto de datos público **Goodbooks-10k** y recomienda libros relacionados con el carrito actual.

## Funcionalidades

- Carga los catálogos y las calificaciones de Goodbooks-10k.
- Usa las calificaciones de 4 o 5 estrellas para formar carritos por usuario.
- Limita el análisis a los 300 libros con más calificaciones positivas, carritos de 2 a 15 libros y un máximo de 5.000 carritos.
- Divide los carritos en conjuntos de entrenamiento (80 %) y prueba (20 %).
- Descubre reglas de asociación usando soporte, confianza y *lift*. Los valores predeterminados son soporte mínimo de 1 % y confianza mínima de 25 %; solo conserva reglas con *lift* mayor que 1.
- Recomienda hasta tres títulos. Si las reglas no bastan, completa las sugerencias con libros del mismo autor y, después, con los más populares.
- Incluye una interfaz web para buscar libros, agregarlos o quitarlos del carrito y ver recomendaciones con portada, autor, calificación y motivo.

## Archivos principales

- `app.py`: aplicación interactiva de Streamlit.
- `recomendador_libreria.py`: carga de datos, construcción del modelo y función de recomendaciones.
- `books.csv` y `ratings.csv` (opcionales): si están junto a los archivos Python, se usan como datos locales. Si no existen, el programa intenta descargarlos del repositorio de Goodbooks-10k en GitHub.

## Requisitos

- Python 3.12 o superior para las versiones actuales de `numpy`, `pandas` y `streamlit`.
- `numpy`, `pandas` y `streamlit`.
- Conexión a Internet durante la primera carga si no se proporcionan los archivos CSV locales.

## Instalación

Desde la carpeta del proyecto, crea y activa un entorno virtual. En macOS o Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy pandas streamlit
```

En Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install numpy pandas streamlit
```

## Ejecutar la aplicación web

Con el entorno virtual activado:

```bash
streamlit run app.py
```

En macOS o Linux también puedes invocar directamente el Python del entorno, sin activarlo:

```bash
./.venv/bin/python -m streamlit run app.py
```

En Windows:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Streamlit mostrará en la terminal la dirección local de la aplicación, normalmente `http://localhost:8501`. Abre esa dirección en el navegador.

## Ejecutar el modelo desde la terminal

Para cargar los datos y mostrar un resumen del catálogo, las reglas y un ejemplo de recomendación:

```bash
python recomendador_libreria.py
```

Si no activaste el entorno virtual en macOS o Linux:

```bash
./.venv/bin/python recomendador_libreria.py
```

## Datos y limitaciones

Los archivos CSV se obtienen del repositorio público [Goodbooks-10k](https://github.com/zygmuntz/goodbooks-10k) cuando no hay copias locales. La carga de datos se almacena en caché mientras la aplicación está en ejecución para evitar reconstruir el modelo en cada interacción. El catálogo mostrado depende de los libros y carritos que superen los filtros configurados; por ello, no necesariamente incluye todos los libros del conjunto original.
