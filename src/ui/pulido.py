import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
[data-testid="stApp"] h1,[data-testid="stApp"] h2,[data-testid="stApp"] h3,[data-testid="stApp"] p,[data-testid="stApp"] label,[data-testid="stApp"] button,[data-testid="stApp"] input,[data-testid="stApp"] textarea{font-family:'Poppins',sans-serif;}
[data-testid="stMain"] .block-container{animation:pk-entra .5s ease;}
@keyframes pk-entra{from{opacity:0;transform:translateY(12px);}to{opacity:1;transform:none;}}
.stButton>button,[data-testid="stFormSubmitButton"]>button{background:linear-gradient(135deg,#D4AF37,#F0CB5A);color:#0A1A33;border:none;border-radius:12px;font-weight:600;padding:.55rem 1.4rem;transition:transform .15s ease,box-shadow .15s ease;}
.stButton>button:hover,[data-testid="stFormSubmitButton"]>button:hover{transform:translateY(-2px);box-shadow:0 6px 18px rgba(212,175,55,.35);color:#0A1A33;border:none;}
.stButton>button:active,[data-testid="stFormSubmitButton"]>button:active{transform:translateY(0);}
[data-baseweb="input"],[data-baseweb="select"]>div,[data-baseweb="textarea"]{border-radius:12px;}
[data-testid="stAlert"]{border-radius:14px;}
[data-testid="stMain"] h2{border-left:4px solid #D4AF37;padding-left:.6rem;}
[data-testid="stAppDeployButton"]{display:none;}
footer{visibility:hidden;}
</style>
"""


def aplicar_pulido():
    st.markdown(CSS, unsafe_allow_html=True)