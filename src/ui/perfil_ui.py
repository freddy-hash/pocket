import streamlit as st

from src.database import perfil


def mostrar_configuracion(usuario):
    """Pantalla Configura tu negocio para cuentas de negocio nuevas."""
    st.markdown(
        """
        <div style="max-width:560px;margin:1rem auto 0 auto;">
          <h2 style="color:#FFFFFF;margin-bottom:4px;">Configura tu negocio</h2>
          <p style="color:#CBD5E1;font-size:14px;">
            Adaptaremos categorías, ventas y alertas al giro de tu empresa antes de entrar.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, col_centro, _ = st.columns([0.15, 1, 0.15])
    with col_centro:
        with st.container(border=True):
            with st.form("form_perfil_negocio", border=False):
                nombre = st.text_input("Nombre de tu negocio", placeholder="Ej. Comedor La Bendición")
                tipo = st.selectbox("¿Qué tipo de negocio tienes?", perfil.TIPOS_NEGOCIO)
                enviar = st.form_submit_button("Guardar y entrar", use_container_width=True)

        if enviar:
            ok, mensaje = perfil.guardar_perfil(usuario["id"], nombre, tipo)
            if ok:
                st.session_state["perfil_negocio"] = perfil.obtener_perfil(usuario["id"])
                st.rerun()
            else:
                st.error(mensaje)