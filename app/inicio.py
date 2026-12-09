"""Punto de entrada del laboratorio virtual en Streamlit."""

from platform import python_version

import streamlit as st


def mostrar_inicio() -> None:
    st.title("Laboratorio de series temporales")
    st.write("Entorno experimental para comparar pronósticos y reproducir evaluaciones.")
    st.info("La aplicación está disponible. La carga de series se habilitará en el siguiente incremento.")


def mostrar_entorno() -> None:
    st.title("Entorno de ejecución")
    st.write("Versiones que está usando esta sesión del laboratorio.")
    with st.container(border=True):
        python, streamlit = st.columns(2)
        python.metric("Python", python_version())
        streamlit.metric("Streamlit", st.__version__)


def ejecutar_aplicacion() -> None:
    st.set_page_config(page_title="Laboratorio de series temporales", layout="wide")
    paginas = [
        st.Page(mostrar_inicio, title="Inicio", icon=":material/home:", default=True),
        st.Page(mostrar_entorno, title="Entorno", icon=":material/settings:", url_path="entorno"),
    ]
    st.navigation(paginas, position="top").run()


if __name__ == "__main__":
    ejecutar_aplicacion()
