import html

import streamlit as st

from src.analytics import inteligencia
from src.database import db

COLOR_SEV = {
    "danger": "#EF4444",
    "warning": "#F59E0B",
    "success": "#10B981",
    "info": "#3B82F6",
}


def mostrar_seccion_alertas(id_usuario):
    aviso = st.session_state.pop("alertas_aviso", None)
    if aviso:
        st.toast(aviso)

    st.subheader("Centro de alertas y recordatorios")

    b1, b2 = st.columns(2)
    if b1.button("Revisar alertas ahora", type="primary", use_container_width=True):
        inteligencia.procesar_recurrentes_pendientes(id_usuario)
        inteligencia.evaluar_alertas(id_usuario)
        st.session_state["alertas_aviso"] = "Alertas actualizadas."
        st.rerun()
    if b2.button("Marcar todas como leídas", use_container_width=True):
        db.marcar_todas_alertas_leidas(id_usuario)
        st.session_state["alertas_aviso"] = "Todas las alertas marcadas como leídas."
        st.rerun()

    tab_centro, tab_config = st.tabs(["Notificaciones", "Configurar alertas"])

    with tab_centro:
        alertas = db.listar_alertas(id_usuario)
        if not alertas:
            with st.container(border=True):
                st.markdown("**Todo en orden**")
                st.write("No tienes alertas pendientes en este momento.")
        else:
            for a in alertas:
                color = COLOR_SEV.get(a["severidad"], "#3B82F6")
                opacidad = "0.65" if a["leida"] else "1.0"
                estado = "Leída" if a["leida"] else "Nueva"
                c_txt, c_act = st.columns([5, 1.2])
                with c_txt:
                    st.markdown(
                        f'<div style="opacity:{opacidad};padding:.8rem 1rem;border-radius:14px;'
                        f'background:rgba(128,128,128,.12);border-left:6px solid {color};margin-bottom:.4rem;">'
                        f'<div style="font-weight:600;">{html.escape(a["titulo"])} '
                        f'<span style="font-size:11px;color:{color};">({estado} · {html.escape(a["fecha"])})</span></div>'
                        f'<div style="font-size:13px;opacity:.9;">{html.escape(a["mensaje"])}</div></div>',
                        unsafe_allow_html=True,
                    )
                with c_act:
                    if not a["leida"]:
                        if st.button("Leída", key=f"al_read_{a['id']}", use_container_width=True):
                            db.marcar_alerta_leida(id_usuario, a["id"])
                            st.rerun()

    with tab_config:
        prefs = db.obtener_preferencias_usuario(id_usuario)
        with st.container(border=True):
            with st.form("form_prefs_alertas", border=False):
                a80 = st.checkbox("Avisar al llegar al 80% de un presupuesto", value=bool(prefs["alerta_80"]))
                a100 = st.checkbox("Avisar al alcanzar o superar el 100%", value=bool(prefs["alerta_100"]))
                arec = st.checkbox("Recordar pagos recurrentes próximos", value=bool(prefs["alerta_recurrentes"]))
                amet = st.checkbox("Avisar cuando una meta supere el 85%", value=bool(prefs["alerta_metas"]))
                ainu = st.checkbox("Detectar gastos inusuales (más del doble del promedio)", value=bool(prefs["alerta_inusual"]))
                hora = st.text_input("Hora preferida de recordatorio", value=prefs.get("hora_recordatorio", "08:30"))
                guardar = st.form_submit_button("Guardar preferencias", type="primary")
            if guardar:
                ok, msg = db.actualizar_preferencias_alertas(id_usuario, a80, a100, arec, amet, ainu, hora)
                if ok:
                    st.session_state["alertas_aviso"] = msg
                    st.rerun()
                