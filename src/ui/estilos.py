import streamlit as st

_BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Poppins:wght@400;500;600;700&display=swap');

html, body, [class*="css"], [data-testid="stAppViewContainer"] {
    font-family: 'Poppins', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

[data-testid="stMetricValue"] {
    font-family: 'JetBrains Mono', 'Poppins', monospace !important;
    font-variant-numeric: tabular-nums;
}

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

div.stButton > button:hover, div.stFormSubmitButton > button:hover {
    filter: brightness(1.06);
}

input, select, textarea {
    border-radius: 12px !important;
}

@media (prefers-reduced-motion: reduce) {
    [data-testid="stAppViewContainer"], [data-testid="stApp"] {
        animation: none !important;
    }
}
"""

_OSCURO_REGLAS = """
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
div[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stMetric"] {
    background-color: #12274A;
    border: 1px solid rgba(212, 175, 55, 0.25) !important;
    border-radius: 16px !important;
    color: #FFFFFF;
}
[data-testid="stMetric"] { padding: 14px 18px; }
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
"""

_CLARO_REGLAS = """
[data-testid="stAppViewContainer"], [data-testid="stApp"] {
    background-color: #F7F9FC !important;
    color: #0A1A33 !important;
}
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3,
[data-testid="stMain"] p, [data-testid="stMain"] label,
[data-testid="stMain"] [data-testid="stMetricValue"],
[data-testid="stMain"] [data-testid="stMetricLabel"] {
    color: #0A1A33 !important;
}
[data-testid="stHeader"] {
    background-color: rgba(247, 249, 252, 0.90) !important;
    backdrop-filter: blur(8px);
}
[data-testid="stSidebar"] {
    background-color: #E6ECF5 !important;
    border-right: 1px solid rgba(10, 26, 51, 0.12) !important;
}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] div {
    color: #0A1A33 !important;
}
div[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stMetric"] {
    background-color: #FFFFFF !important;
    border: 1px solid rgba(184, 134, 11, 0.30) !important;
    border-radius: 16px !important;
    color: #0A1A33 !important;
}
[data-testid="stMetric"] { padding: 14px 18px; }
[data-testid="stMain"] [data-baseweb="input"],
[data-testid="stMain"] [data-baseweb="base-input"],
[data-testid="stMain"] [data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    color: #0A1A33 !important;
}
[data-testid="stMain"] input { color: #0A1A33 !important; }
div.stButton > button[kind="secondary"],
[data-testid="stBaseButton-secondary"] {
    background: #FFFFFF !important;
    background-image: none !important;
    color: #0A1A33 !important;
    border: 1px solid rgba(184, 134, 11, 0.45) !important;
}
div.stButton > button[kind="secondary"] *,
[data-testid="stBaseButton-secondary"] * {
    color: #0A1A33 !important;
}
"""


def aplicar_estilos(tema="oscuro"):
    """Inyecta la paleta bancaria de Pocket aplicando claro, oscuro o automático."""
    if tema == "claro":
        bloque_tema = _CLARO_REGLAS
    elif tema == "auto":
        bloque_tema = _OSCURO_REGLAS + f"\n@media (prefers-color-scheme: light) {{\n{_CLARO_REGLAS}\n}}"
    else:
        bloque_tema = _OSCURO_REGLAS

    st.markdown(f"<style>\n{_BASE_CSS}\n{bloque_tema}\n</style>", unsafe_allow_html=True)