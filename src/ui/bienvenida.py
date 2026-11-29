import streamlit as st

CSS = """

<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;700&display=swap');
.pk-overlay{position:fixed;inset:0;z-index:999999;display:flex;flex-direction:column;align-items:center;justify-content:center;background:radial-gradient(circle at 50% 30%,#12274A 0%,#0A1A33 70%);font-family:'Poppins',sans-serif;animation:pk-salida .6s ease 3.2s forwards;}
.pk-escena{position:relative;width:140px;height:190px;}
.pk-moneda{position:absolute;top:-140px;left:50%;margin-left:-32px;width:64px;height:64px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#FFE08A,#D4AF37 60%,#A67C00);border:3px solid #F5D77A;display:flex;align-items:center;justify-content:center;color:#7A5A00;font-weight:700;font-size:28px;z-index:1;animation:pk-caida 1.2s cubic-bezier(.5,0,.9,.6) .4s forwards;}
.pk-bolsillo{position:absolute;bottom:0;left:0;width:140px;height:100px;z-index:2;background:linear-gradient(#1B3A6B,#12274A);border:3px solid #D4AF37;border-top:3px dashed #D4AF37;border-radius:0 0 50px 50px;}
.pk-titulo{margin-top:28px;color:#D4AF37;font-size:44px;font-weight:700;opacity:0;animation:pk-aparece .7s ease 1.7s forwards;}
.pk-frase{margin-top:4px;color:#E6ECF5;font-size:16px;opacity:0;animation:pk-aparece .7s ease 2.2s forwards;}
@keyframes pk-caida{from{top:-140px;transform:rotateY(0deg);}to{top:100px;transform:rotateY(720deg);}}
@keyframes pk-aparece{from{opacity:0;transform:translateY(10px);}to{opacity:1;transform:none;}}
@keyframes pk-salida{to{opacity:0;visibility:hidden;}}
@keyframes pk-oculto{0%,90%{opacity:0;}100%{opacity:1;}}
</style>
"""

HTML = """
<div class="pk-overlay">
<div class="pk-escena">
<div class="pk-moneda">$</div>
<div class="pk-bolsillo"></div>
</div>
<div class="pk-titulo">Pocket</div>
<div class="pk-frase">Tus finanzas en tu bolsillo</div>
</div>
"""


def mostrar_bienvenida():
    if st.session_state.get("bienvenida_vista"):
        return
    st.session_state["bienvenida_vista"] = True
    st.markdown(CSS + HTML, unsafe_allow_html=True)