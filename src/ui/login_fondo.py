import streamlit as st

CSS = """
<style>
[data-testid="stApp"]{background:linear-gradient(-45deg,#0A1A33,#12274A,#1B3A6B,#3A2E0A,#0A1A33);background-size:400% 400%;animation:pk-fondo 20s ease infinite;}
@keyframes pk-fondo{0%{background-position:0% 50%;}50%{background-position:100% 50%;}100%{background-position:0% 50%;}}
[data-testid="stForm"]{background:rgba(10,26,51,.72);border:1px solid #D4AF37;border-radius:16px;padding:1.2rem;backdrop-filter:blur(6px);}
[data-testid="stMain"] h1,[data-testid="stMain"] p,[data-testid="stMain"] label,[data-testid="stMain"] button[role="tab"]{color:#FFFFFF !important;}
[data-testid="stMain"] h1{color:#D4AF37 !important;}
</style>
"""


def aplicar_fondo_login():
    st.markdown(CSS, unsafe_allow_html=True)