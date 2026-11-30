import streamlit as st

CSS = """
<style>
[data-testid="stAppViewContainer"], [data-testid="stApp"] {
    background: linear-gradient(135deg, #071224 0%, #0A1A33 35%, #163362 65%, #3B2E10 88%, #0A1A33 100%) !important;
    background-size: 260% 260% !important;
    animation: pk-fondo 16s ease infinite;
    color: #FFFFFF !important;
}

@keyframes pk-fondo {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

[data-testid="stHeader"] {
    background: transparent !important;
    border-bottom: none !important;
}

[data-testid="stMainBlockContainer"] {
    max-width: 1080px !important;
    padding-top: 2.2rem !important;
    padding-bottom: 1.5rem !important;
}

/* Textos de etiquetas y opciones sin afectar botones ni tarjetas */
[data-testid="stMain"] label,
[data-testid="stMain"] label p,
[data-testid="stMain"] [data-testid="stCaptionContainer"] p,
[data-testid="stMain"] [data-testid="stRadio"] p {
    color: #E2E8F0 !important;
}

/* Título principal editorial sin bordes ni línea lateral */
.pk-hero-title {
    margin-top: 20px;
    font-size: 34px;
    font-weight: 600;
    line-height: 1.18;
    color: #FFFFFF !important;
    border: none !important;
    padding: 0 !important;
}

/* SOLO los 2 contenedores con border=True (sin tocar contenedores padres) */
div[data-testid="stVerticalBlockBorderWrapper"]:has(.pk-demo-box-mark) {
    background: rgba(10, 26, 51, 0.76) !important;
    border: 1px solid rgba(212, 175, 55, 0.30) !important;
    border-radius: 16px !important;
    backdrop-filter: blur(10px);
}

div[data-testid="stVerticalBlockBorderWrapper"]:has(.pk-auth-box-mark) {
    background: rgba(10, 26, 51, 0.92) !important;
    border: 1px solid rgba(212, 175, 55, 0.50) !important;
    border-radius: 16px !important;
    box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.55) !important;
    backdrop-filter: blur(12px);
}

/* Campos de entrada oscuros */
[data-testid="stMain"] [data-baseweb="input"],
[data-testid="stMain"] [data-baseweb="base-input"] {
    background-color: #12274A !important;
    border: 1px solid #475569 !important;
    border-radius: 12px !important;
}

[data-testid="stMain"] [data-baseweb="input"]:focus-within,
[data-testid="stMain"] [data-baseweb="base-input"]:focus-within {
    border-color: #D4AF37 !important;
}

[data-testid="stMain"] input {
    background-color: transparent !important;
    color: #FFFFFF !important;
    min-height: 44px !important;
}

[data-testid="stMain"] input::placeholder {
    color: #94A3B8 !important;
}

/* Botones principales dorados con texto oscuro */
[data-testid="stMain"] [data-testid="stBaseButton-primary"],
[data-testid="stMain"] button[kind="primary"] {
    background: linear-gradient(90deg, #C89E24 0%, #E3C258 100%) !important;
    border: none !important;
    color: #0A1A33 !important;
    min-height: 44px !important;
}

[data-testid="stMain"] [data-testid="stBaseButton-primary"] *,
[data-testid="stMain"] button[kind="primary"] * {
    color: #0A1A33 !important;
    font-weight: 600 !important;
}

/* Pestaña inactiva en selector Iniciar sesión / Crear cuenta */
.st-key-tab_login_btn button[kind="secondary"],
.st-key-tab_login_btn [data-testid="stBaseButton-secondary"],
.st-key-tab_reg_btn button[kind="secondary"],
.st-key-tab_reg_btn [data-testid="stBaseButton-secondary"] {
    background: #12274A !important;
    background-image: none !important;
    border: 1px solid rgba(71, 85, 105, 0.7) !important;
    min-height: 44px !important;
}

.st-key-tab_login_btn button[kind="secondary"] *,
.st-key-tab_login_btn [data-testid="stBaseButton-secondary"] *,
.st-key-tab_reg_btn button[kind="secondary"] *,
.st-key-tab_reg_btn [data-testid="stBaseButton-secondary"] * {
    color: #CBD5E1 !important;
    font-weight: 500 !important;
}

/* Botones Demo Personal / Demo Negocio estilo tarjeta azul marino */
.st-key-btn_demo_p button,
.st-key-btn_demo_n button {
    background: rgba(18, 39, 74, 0.94) !important;
    background-image: none !important;
    border: 1px solid rgba(212, 175, 55, 0.30) !important;
    border-radius: 12px !important;
    min-height: 62px !important;
    justify-content: flex-start !important;
    text-align: left !important;
    padding: 10px 14px !important;
}

.st-key-btn_demo_p button:hover,
.st-key-btn_demo_n button:hover {
    background: #18325E !important;
    background-image: none !important;
    border-color: rgba(212, 175, 55, 0.70) !important;
}

.st-key-btn_demo_p button p,
.st-key-btn_demo_n button p {
    white-space: pre-line !important;
    text-align: left !important;
    color: #FFFFFF !important;
    font-size: 12.5px !important;
    line-height: 1.45 !important;
}

/* Botón sutil Restaurar datos demo */
.st-key-btn_reset_demo button {
    background: transparent !important;
    background-image: none !important;
    border: 1px solid rgba(255, 255, 255, 0.14) !important;
    min-height: 36px !important;
    padding: 4px 10px !important;
    border-radius: 10px !important;
}

.st-key-btn_reset_demo button:hover {
    background: rgba(255, 255, 255, 0.10) !important;
    background-image: none !important;
}

.st-key-btn_reset_demo button p {
    color: #CBD5E1 !important;
    font-size: 12px !important;
    font-weight: 500 !important;
}

/* Expander Privacidad y términos */
[data-testid="stMain"] [data-testid="stExpander"] {
    background: rgba(10, 26, 51, 0.55) !important;
    border: 1px solid rgba(212, 175, 55, 0.22) !important;
    border-radius: 12px !important;
}

[data-testid="stMain"] [data-testid="stExpander"] summary p,
[data-testid="stMain"] [data-testid="stExpander"] div p {
    color: #CBD5E1 !important;
}
</style>
"""


def aplicar_fondo_login():
    st.markdown(CSS, unsafe_allow_html=True)