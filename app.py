import time

import streamlit as st
from streamlit_option_menu import option_menu

from src.analytics import inteligencia
from src.database import db, perfil
from src.ui import (
    ajustes_ui,
    alertas_ui,
    asistente_ui,
    auth_ui,
    bienvenida,
    contexto,
    estilos,
    gastos_ui,
    graficos_ui,
    idioma,
    ingresos_ui,
    inicio_ui,
    login_fondo,
    metas_ui,
    negocio_ui,
    perfil_ui,
    presupuestos_ui,
    pulido,
    recorrido,
    recurrentes_ui,
    reportes_ui,
)

st.set_page_config(page_title="Pocket — Tus finanzas en tu bolsillo", layout="wide")

usuario = auth_ui.usuario_actual()
tema_activo = "oscuro"
if usuario is not None:
    if st.session_state.get("tema_uid") != usuario["id"]:
        st.session_state["tema_app"] = db.obtener_preferencias_usuario(usuario["id"]).get("tema", "oscuro")
        st.session_state["tema_uid"] = usuario["id"]
    tema_activo = st.session_state.get("tema_app", "oscuro")

estilos.aplicar_estilos(tema_activo)
pulido.aplicar_pulido()
idioma.forzar_espanol()
bienvenida.mostrar_bienvenida()

if not st.session_state.get("respaldo_hecho"):
    try:
        db.respaldar_bd()
    except Exception:
        pass
    st.session_state["respaldo_hecho"] = True

if usuario is None:
    st.session_state.pop("ultima_actividad", None)
    st.session_state.pop("inteligencia_uid", None)
    st.session_state.pop("tema_uid", None)
    login_fondo.aplicar_fondo_login()
    auth_ui.mostrar_autenticacion()
else:
    ahora = time.time()
    ultima = st.session_state.get("ultima_actividad")
    if ultima and (ahora - ultima) > 1800:
        auth_ui.cerrar_sesion()
        st.warning("Tu sesión cerró por inactividad (30 min). Inicia sesión de nuevo.")
        st.rerun()
    st.session_state["ultima_actividad"] = ahora

    if st.session_state.get("inteligencia_uid") != usuario["id"]:
        try:
            inteligencia.procesar_recurrentes_pendientes(usuario["id"])
            inteligencia.evaluar_alertas(usuario["id"])
        except Exception:
            pass
        st.session_state["inteligencia_uid"] = usuario["id"]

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

    if recorrido.mostrar_recorrido_si_aplica(usuario):
        st.stop()

    menu = contexto.menu_items()
    claves = [m[0] for m in menu]
    sin_leer = db.contar_alertas_no_leidas(usuario["id"])
    forzar_idx = st.session_state.pop("nav_forzar_idx", None)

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
            default_index=0,
            manual_select=forzar_idx,
            key=f"nav_menu_{contexto.tipo_cuenta()}",
            styles={
                "container": {"background-color": "transparent", "padding": "0"},
                "icon": {"color": "#D4AF37"},
                "nav-link": {"font-size": "14px", "border-radius": "10px", "margin": "2px 0"},
                "nav-link-selected": {
                    "background-color": "rgba(212,175,55,0.18)",
                    "color": "#D4AF37",
                    "border": "1px solid rgba(212,175,55,0.4)",
                },
            },
        )
        auth_ui.mostrar_barra_usuario()

    opcion = next(m[0] for m in menu if m[1] == elegida)
    st.session_state["opcion_menu"] = opcion

    h_izq, h_der = st.columns([4, 1])
    h_izq.markdown(
        f"<div style='font-size:15px;font-weight:600;padding-top:6px;'>/ {elegida}</div>",
        unsafe_allow_html=True,
    )
    etiqueta_alerta = f"Alertas ({sin_leer})" if sin_leer > 0 else "Alertas"
    if h_der.button(etiqueta_alerta, key="top_alertas", use_container_width=True):
        st.session_state["nav_forzar_idx"] = claves.index("alertas")
        st.rerun()

    if opcion == "inicio":
        inicio_ui.mostrar_inicio(usuario)
    elif opcion == "negocio":
        negocio_ui.mostrar_negocio(usuario["id"])
    elif opcion == "gastos":
        gastos_ui.mostrar_formulario_gasto(usuario["id"])
        gastos_ui.mostrar_lista_gastos(usuario["id"])
        graficos_ui.mostrar_grafico(usuario["id"])
    elif opcion == "ingresos":
        ingresos_ui.mostrar_seccion_ingresos(usuario["id"])
    elif opcion == "recurrentes":
        recurrentes_ui.mostrar_seccion_recurrentes(usuario["id"])
    elif opcion == "presupuestos":
        presupuestos_ui.mostrar_seccion_presupuestos(usuario["id"])
    elif opcion == "metas":
        metas_ui.mostrar_seccion_metas(usuario["id"])
    elif opcion == "reportes":
        reportes_ui.mostrar_seccion_reportes(usuario["id"])
    elif opcion == "asistente":
        asistente_ui.mostrar_seccion_asistente(usuario["id"])
    elif opcion == "alertas":
        alertas_ui.mostrar_seccion_alertas(usuario["id"])
    elif opcion == "ajustes":
        ajustes_ui.mostrar_seccion_ajustes(usuario)