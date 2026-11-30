import streamlit as st

from src.database import perfil


def mostrar_configuracion(usuario):
    """Pantalla que se muestra una sola vez al entrar con una cuenta de negocio nueva."""
    st.subheader("Configura tu negocio")
    st.write("Cuéntanos a qué se dedica tu negocio para clasificar bien tus gastos.")

    with st.container(border=True):
        with st.form("form_perfil_negocio", border=False):
            nombre = st.text_input("Nombre de tu negocio", placeholder="Ej. Boutique Ana")
            tipo = st.selectbox("¿Qué tipo de negocio tienes?", perfil.TIPOS_NEGOCIO)
            enviar = st.form_submit_button("Guardar y entrar")

    if enviar:
        ok, mensaje = perfil.guardar_perfil(usuario["id"], nombre, tipo)
        if ok:
            st.session_state["perfil_negocio"] = perfil.obtener_perfil(usuario["id"])
            st.rerun()
        else:
            st.error(mensaje)