import plotly.graph_objects as go
import streamlit as st

from src.database import db
from src.ui import contexto
from src.ui.gastos_ui import COLORES, COLOR_DEFECTO

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
DORADO = "#D4AF37"


def _figura_dona(gastos):
    por_categoria = {}
    for g in gastos:
        por_categoria[g["categoria"]] = por_categoria.get(g["categoria"], 0.0) + g["monto"]

    nombres = list(por_categoria.keys())
    valores = [por_categoria[n] for n in nombres]

    figura = go.Figure(
        go.Pie(
            labels=nombres,
            values=valores,
            hole=0.62,
            marker=dict(colors=[COLORES.get(n, COLOR_DEFECTO) for n in nombres]),
            textinfo="percent",
            hovertemplate="%{label}<br>$%{value:,.2f}<extra></extra>",
        )
    )
    figura.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#94A3B8"),
        margin=dict(t=10, b=10, l=10, r=10),
        height=390,
        legend=dict(orientation="h", y=-0.1),
        annotations=[
            dict(
                text=f"<b>${sum(valores):,.2f}</b><br>total",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(size=18, color="#D4AF37"),
            )
        ],
    )
    return figura


def _figura_barras(gastos):
    por_mes = {}
    for g in gastos:
        clave = str(g["fecha"])[:7]
        if len(clave) == 7 and clave[:4].isdigit() and clave[5:7].isdigit():
            por_mes[clave] = por_mes.get(clave, 0.0) + g["monto"]

    claves = sorted(por_mes)[-6:]
    etiquetas = [MESES[int(c[5:7]) - 1] + " " + c[2:4] for c in claves]
    valores = [por_mes[c] for c in claves]

    figura = go.Figure(
        go.Bar(
            x=etiquetas,
            y=valores,
            marker_color=DORADO,
            text=[f"${v:,.0f}" for v in valores],
            textposition="outside",
            hovertemplate="%{x}<br>$%{y:,.2f}<extra></extra>",
        )
    )
    figura.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#94A3B8"),
        margin=dict(t=30, b=10, l=10, r=10),
        height=390,
        yaxis=dict(showgrid=False, visible=False),
        xaxis=dict(showgrid=False),
    )
    return figura


def mostrar_grafico(id_usuario):
    st.subheader(contexto.t("graf_titulo"))

    gastos = db.listar_gastos(id_usuario)
    if not gastos:
        with st.container(border=True):
            st.markdown("**Aún no hay datos**")
            st.write("Registra tu primer gasto para ver tus gráficos.")
        return

    tab_categoria, tab_mes = st.tabs(["Por categoría", "Mes a mes"])
    with tab_categoria:
        st.plotly_chart(_figura_dona(gastos), use_container_width=True)
    with tab_mes:
        st.plotly_chart(_figura_barras(gastos), use_container_width=True)