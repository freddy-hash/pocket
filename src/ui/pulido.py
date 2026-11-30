import streamlit as st

CSS = """
<style>
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
    border-radius: 12px;
}
[data-testid="stAlert"] {
    border-radius: 14px;
}
[data-testid="stAppDeployButton"] {
    display: none;
}
footer {
    visibility: hidden;
}
</style>
"""


def aplicar_pulido():
    st.markdown(CSS, unsafe_allow_html=True)