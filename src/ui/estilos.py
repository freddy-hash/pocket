import streamlit as st

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Poppins:wght@400;500;600;700&display=swap');

html, body, [class*="css"], [data-testid="stAppViewContainer"] {
    font-family: 'Poppins', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* Fondo y superficies modo oscuro (identidad Pocket) */
[data-testid="stAppViewContainer"], [data-testid="stApp"] {
    background-color: #0A1A33;
    color: #FFFFFF;
}

[data-testid="stSidebar"] {
    background-color: #0E203D;
    border-right: 1px solid rgba(212, 175, 55, 0.20);
}

[data-testid="stHeader"] {
    background-color: rgba(10, 26, 51, 0.85);
    backdrop-filter: blur(8px);
}

/* Tarjetas limpias */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #12274A;
    border: 1px solid rgba(212, 175, 55, 0.25) !important;
    border-radius: 16px !important;
}

[data-testid="stMetric"] {
    background-color: #12274A;
    border: 1px solid rgba(212, 175, 55, 0.25);
    border-radius: 16px;
    padding: 14px 18px;
}

[data-testid="stMetricValue"] {
    font-family: 'JetBrains Mono', 'Poppins', monospace !important;
    font-variant-numeric: tabular-nums;
}

/* Botones táctiles >= 44px con acento dorado */
div.stButton > button, div.stFormSubmitButton > button {
    min-height: 44px;
    border-radius: 12px !important;
    font-weight: 600 !important;
    transition: transform 0.15s ease, filter 0.15s ease, background 0.15s ease;
}

div.stButton > button[kind="primary"],
div.stFormSubmitButton > button[kind="primary"],
div.stFormSubmitButton > button,
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primaryFormSubmit"] {
    background: linear-gradient(90deg, #C89E24 0%, #E3C258 100%) !important;
    color: #0A1A33 !important;
    border: none !important;
}

div.stButton > button[kind="primary"] *,
div.stFormSubmitButton > button[kind="primary"] *,
[data-testid="stBaseButton-primary"] *,
[data-testid="stBaseButton-primaryFormSubmit"] * {
    color: #0A1A33 !important;
    font-weight: 600 !important;
}

div.stButton > button[kind="secondary"],
[data-testid="stBaseButton-secondary"] {
    background: #12274A !important;
    background-image: none !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(212, 175, 55, 0.35) !important;
}

div.stButton > button[kind="secondary"] *,
[data-testid="stBaseButton-secondary"] * {
    color: #FFFFFF !important;
}

div.stButton > button:hover, div.stFormSubmitButton > button:hover {
    filter: brightness(1.06);
}

/* Campos de entrada */
input, select, textarea {
    border-radius: 12px !important;
}

/* Adaptación automática al modo claro del celular/PC */
@media (prefers-color-scheme: light) {
    [data-testid="stAppViewContainer"], [data-testid="stApp"] {
        background-color: #F7F9FC;
        color: #0A1A33;
    }
    [data-testid="stSidebar"] {
        background-color: #E6ECF5;
        border-right: 1px solid rgba(10, 26, 51, 0.12);
    }
    div[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border-color: rgba(184, 134, 11, 0.28) !important;
        color: #0A1A33;
    }
    div.stButton > button[kind="secondary"],
    [data-testid="stBaseButton-secondary"] {
        background: #FFFFFF !important;
        background-image: none !important;
        color: #0A1A33 !important;
        border-color: rgba(184, 134, 11, 0.45) !important;
    }
    div.stButton > button[kind="secondary"] *,
    [data-testid="stBaseButton-secondary"] * {
        color: #0A1A33 !important;
    }
}

/* Solo pausar el fondo degradado si el sistema pide menos movimiento (sin cortar el splash) */
@media (prefers-reduced-motion: reduce) {
    [data-testid="stAppViewContainer"], [data-testid="stApp"] {
        animation: none !important;
    }
}
</style>
"""


def aplicar_estilos():
    """Inyecta la paleta bancaria de Pocket con Poppins y modo claro/oscuro automático."""
    st.markdown(_CSS, unsafe_allow_html=True)