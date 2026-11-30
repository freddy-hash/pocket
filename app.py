import streamlit as st
from src.database import perfil
from src.ui import auth_ui, bienvenida, contexto, estilos, gastos_ui, graficos_ui, idioma, login_fondo, negocio_ui, perfil_ui, presupuestos_ui, metas_ui, pulido, reportes_ui
from streamlit_option_menu import option_menu

st.set_page_config(page_title="Pocket", page_icon="💰")
estilos.aplicar_estilos()
pulido.aplicar_pulido()
idioma.forzar_espanol()
bienvenida.mostrar_bienvenida()
st.title("💰 Pocket")

usuario = auth_ui.usuario_actual()

if usuario is None:
    login_fondo.aplicar_fondo_login()
    st.write("Controla tus finanzas personales o las de tu negocio. Inicia sesión o crea tu cuenta.")
    auth_ui.mostrar_autenticacion()
else:
    auth_ui.mostrar_barra_usuario()
    if not st.session_state.get("saludo_visto"):
        st.session_state["saludo_visto"] = True
        st.toast(f"Bienvenida/o, {usuario['nombre']}", icon="✅")

    if contexto.es_negocio():
        if st.session_state.get("perfil_uid") != usuario["id"]:
            st.session_state["perfil_negocio"] = perfil.obtener_perfil(usuario["id"])
            st.session_state["perfil_uid"] = usuario["id"]
        if not contexto.tipo_negocio():
            perfil_ui.mostrar_configuracion(usuario)
            st.stop()

    menu = contexto.menu_items()
    with st.sidebar:
        elegida = option_menu(
            contexto.t("menu_titulo"),
            [m[1] for m in menu],
            icons=[m[2] for m in menu],
            default_index=0,
            styles={
                "container": {"background-color": "transparent", "padding": "0"},
                "icon": {"color": "#D4AF37"},
                "nav-link-selected": {"background-color": "#D4AF37", "color": "#0A1A33"},
            },
        )
    opcion = next(m[0] for m in menu if m[1] == elegida)

    if opcion == "negocio":
        negocio_ui.mostrar_negocio(usuario["id"])
    elif opcion == "gastos":
        gastos_ui.mostrar_formulario_gasto(usuario["id"])
        gastos_ui.mostrar_lista_gastos(usuario["id"])
        graficos_ui.mostrar_grafico(usuario["id"])
    elif opcion == "presupuestos":
        presupuestos_ui.mostrar_seccion_presupuestos(usuario["id"])
    elif opcion == "metas":
        metas_ui.mostrar_seccion_metas(usuario["id"])
    elif opcion == "reportes":
        reportes_ui.mostrar_seccion_reportes(usuario["id"])