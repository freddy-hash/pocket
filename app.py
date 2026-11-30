import streamlit as st
from streamlit_option_menu import option_menu

from src.database import db, perfil
from src.ui import (
    auth_ui,
    bienvenida,
    contexto,
    estilos,
    gastos_ui,
    graficos_ui,
    idioma,
    inicio_ui,
    login_fondo,
    metas_ui,
    negocio_ui,
    perfil_ui,
    presupuestos_ui,
    pulido,
    recorrido,
    reportes_ui,
)

st.set_page_config(page_title="Pocket — Tus finanzas en tu bolsillo", layout="wide")
estilos.aplicar_estilos()
pulido.aplicar_pulido()
idioma.forzar_espanol()
bienvenida.mostrar_bienvenida()

usuario = auth_ui.usuario_actual()

if usuario is None:
    login_fondo.aplicar_fondo_login()
    auth_ui.mostrar_autenticacion()
else:
    if not st.session_state.get("saludo_visto"):
        st.session_state["saludo_visto"] = True
        st.toast(f"Bienvenida/o, {usuario['nombre']}")

    if contexto.es_negocio():
        if st.session_state.get("perfil_uid") != usuario["id"]:
            st.session_state["perfil_negocio"] = perfil.obtener_perfil(usuario["id"])
            st.session_state["perfil_uid"] = usuario["id"]
        if not contexto.tipo_negocio():
            perfil_ui.mostrar_configuracion(usuario)
            st.stop()

    # Recorrido inicial de 3 tarjetas (Personal y Negocio)
    if recorrido.mostrar_recorrido_si_aplica(usuario):
        st.stop()

    menu = contexto.menu_items()
    claves = [m[0] for m in menu]
    opcion_actual = st.session_state.get("opcion_menu", "inicio")
    if opcion_actual not in claves:
        opcion_actual = "inicio"
    indice_actual = claves.index(opcion_actual)

    sin_leer = db.contar_alertas_no_leidas(usuario["id"])

    with st.sidebar:
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;gap:10px;padding:6px 4px 14px 4px;">
              <div style="width:34px;height:34px;border-radius:10px;background:#0A1A33;border:1.5px solid #D4AF37;display:flex;align-items:center;justify-content:center;color:#D4AF37;font-weight:700;">$</div>
              <div>
                <div class="notranslate" translate="no" style="font-weight:700;font-size:16px;">Pocket</div>
                <div style="font-size:11px;color:#94A3B8;">{contexto.nombre_negocio() if contexto.es_negocio() else "Cuenta Personal"}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        elegida = option_menu(
            None,
            [m[1] for m in menu],
            icons=[m[2] for m in menu],
            default_index=indice_actual,
            styles={
                "container": {"background-color": "transparent", "padding": "0"},
                "icon": {"color": "#D4AF37"},
                "nav-link": {"font-size": "14px", "border-radius": "10px", "margin": "2px 0"},
                "nav-link-selected": {"background-color": "rgba(212,175,55,0.18)", "color": "#D4AF37", "border": "1px solid rgba(212,175,55,0.4)"},
            },
        )
        auth_ui.mostrar_barra_usuario()

    opcion = next(m[0] for m in menu if m[1] == elegida)
    st.session_state["opcion_menu"] = opcion

    # Barra superior compacta con título y contador de alertas
    h_izq, h_der = st.columns([4, 1])
    h_izq.markdown(
        f"<div style='font-size:15px;font-weight:600;padding-top:6px;'>/ {elegida}</div>",
        unsafe_allow_html=True,
    )
    etiqueta_alerta = f"Alertas ({sin_leer})" if sin_leer > 0 else "Alertas"
    if h_der.button(etiqueta_alerta, key="top_alertas", use_container_width=True):
        st.session_state["opcion_menu"] = "alertas"
        st.rerun()

    if opcion == "inicio":
        inicio_ui.mostrar_inicio(usuario)
    elif opcion == "negocio":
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
    else:
        st.info(f"La sección **{elegida}** la conectamos en la Fase 2, justo después de probar esta Fase 1.")