import re

import streamlit as st

from src.analytics import inteligencia
from src.database import db
from src.ui import contexto


def _escapar_dolares(texto):
    """Evita que Streamlit interprete pares de '$' como fórmulas matemáticas LaTeX."""
    return re.sub(r"(?<!\\)\$", r"\\$", str(texto or ""))


def _enviar_pregunta(id_usuario, texto):
    texto = (texto or "").strip()
    if not texto:
        return
    db.guardar_mensaje_chat(id_usuario, "usuario", texto, fuente="usuario")
    respuesta, fuente = inteligencia.responder_asistente(id_usuario, texto, contexto.tipo_cuenta())
    db.guardar_mensaje_chat(id_usuario, "asistente", respuesta, fuente=fuente)


def mostrar_seccion_asistente(id_usuario):
    st.subheader("Asistente financiero Pocket")

    estado_motor = (
        "Motor activo: Gemini 2.5 Flash conectado a tus datos reales en Pocket."
        if inteligencia.gemini_disponible()
        else "Motor activo: Modo local offline (agrega GEMINI_API_KEY en .streamlit/secrets.toml para activar Gemini completo)."
    )

    c_info, c_clr = st.columns([4, 1])
    c_info.caption(
        f"{estado_motor} Orientación educativa, no sustituye asesoría financiera profesional."
    )
    if c_clr.button("Limpiar chat", use_container_width=True):
        db.limpiar_chat(id_usuario)
        st.rerun()

    st.markdown("**Preguntas rápidas:**")
    q1, q2, q3, q4 = st.columns(4)
    if q1.button("¿Cómo va mi mes?", use_container_width=True):
        _enviar_pregunta(id_usuario, "¿Cómo va mi mes?")
        st.rerun()
    if q2.button("¿Dónde puedo ahorrar?", use_container_width=True):
        _enviar_pregunta(id_usuario, "¿Dónde puedo ahorrar más?")
        st.rerun()
    if q3.button("¿Cómo van mis metas?", use_container_width=True):
        _enviar_pregunta(id_usuario, "¿Cómo van mis metas de ahorro?")
        st.rerun()
    if q4.button("Proyección fin de mes", use_container_width=True):
        _enviar_pregunta(id_usuario, "¿Cuál es mi proyección de fin de mes?")
        st.rerun()

    historial = db.listar_chat(id_usuario)
    if not historial:
        with st.container(border=True):
            st.markdown("**Hola, soy el asistente de Pocket.**")
            st.write("Toca una pregunta rápida arriba o escribe tu consulta abajo.")
    else:
        for msg in historial:
            rol = "user" if msg["rol"] == "usuario" else "assistant"
            with st.chat_message(rol):
                st.markdown(_escapar_dolares(msg["mensaje"]))

    with st.form("form_chat_asistente", clear_on_submit=True):
        f_txt, f_btn = st.columns([4.5, 1])
        pregunta = f_txt.text_input(
            "Pregunta",
            label_visibility="collapsed",
            placeholder="Pregúntame sobre tus gastos, presupuesto, metas o negocio...",
        )
        enviar = f_btn.form_submit_button("Enviar", type="primary", use_container_width=True)
    if enviar and pregunta.strip():
        _enviar_pregunta(id_usuario, pregunta)
        st.rerun()