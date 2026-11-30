import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.database import db
from src.ui import contexto


def _ir_a(clave_menu):
    st.session_state["opcion_menu"] = clave_menu
    st.rerun()


def mostrar_inicio(usuario):
    """Pantalla principal Inicio con balance, 3 métricas, 6 meses, próximos pagos y metas."""
    uid = usuario["id"]
    datos = db.resumen_inicio(uid)
    es_neg = contexto.es_negocio()
    primer_nombre = (usuario.get("nombre") or "Usuario").split()[0]

    # Tarjeta principal de saldo
    with st.container(border=True):
        c_izq, c_der = st.columns([1.4, 1])
        with c_izq:
            subtitulo = (
                f"{contexto.nombre_negocio()} · {contexto.tipo_negocio()} · {datos['mes_actual']}"
                if es_neg
                else f"Resumen mensual personal · {datos['mes_actual']}"
            )
            st.markdown(
                f"<span style='color:#E2C974;font-size:12px;'>{subtitulo}</span>",
                unsafe_allow_html=True,
            )
            st.markdown(f"<h2 style='margin:4px 0 10px 0;'>Hola, {primer_nombre}</h2>", unsafe_allow_html=True)
            etiqueta_bal = "Ganancia neta del mes" if es_neg else "Balance disponible del mes"
            st.markdown(
                f"<div style='font-size:12px;color:#CBD5E1;'>{etiqueta_bal}</div>"
                f"<div style='font-size:36px;font-weight:700;font-family:JetBrains Mono,monospace;'>"
                f"${datos['balance_mes']:,.2f}</div>",
                unsafe_allow_html=True,
            )
        with c_der:
            st.write("")
            b1, b2 = st.columns(2)
            with b1:
                if st.button("+ Agregar gasto", type="primary", use_container_width=True):
                    _ir_a("gastos")
            with b2:
                texto_ing = "Registrar venta" if es_neg else "Agregar ingreso"
                if st.button(texto_ing, use_container_width=True):
                    _ir_a("negocio" if es_neg else "ingresos")

    # 3 tarjetas KPI
    k1, k2, k3 = st.columns(3)
    k1.metric("Ventas e ingresos" if es_neg else "Ingresado este mes", f"${datos['ingresos_mes']:,.2f}")
    k2.metric("Gastos operativos" if es_neg else "Gastado este mes", f"${datos['gastos_mes']:,.2f}")
    k3.metric("Ahorrado en metas", f"${datos['ahorrado_metas']:,.2f}")

    # Recomendación del asistente
    with st.container(border=True):
        r1, r2 = st.columns([3, 1])
        r1.markdown(
            "<span style='color:#D4AF37;font-size:12px;font-weight:600;'>Recomendación del asistente</span><br>"
            f"<span style='font-size:14px;'>{datos['recomendacion']}</span>",
            unsafe_allow_html=True,
        )
        if r2.button("Preguntar al asistente", use_container_width=True):
            _ir_a("asistente")

    # Gráfico 6 meses + Próximos pagos y Metas
    g_col, d_col = st.columns([1.35, 1], gap="medium")

    with g_col:
        with st.container(border=True):
            st.subheader("Últimos 6 meses")
            st.caption("Comparativa entre entradas y salidas")
            df = pd.DataFrame(datos["serie_6_meses"])
            fig = go.Figure()
            fig.add_bar(
                x=df["mes"],
                y=df["ingresos"],
                name="Ventas" if es_neg else "Ingresos",
                marker_color="#10B981",
            )
            fig.add_bar(
                x=df["mes"],
                y=df["gastos"],
                name="Gastos",
                marker_color="#D4AF37",
            )
            fig.update_layout(
                barmode="group",
                height=260,
                margin=dict(l=10, r=10, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                legend=dict(orientation="h", yanchor="bottom", y=1.02),
            )
            st.plotly_chart(fig, use_container_width=True)

    with d_col:
        with st.container(border=True):
            p_h1, p_h2 = st.columns([2, 1])
            p_h1.subheader("Próximos pagos")
            if p_h2.button("Ver todos", key="ini_ver_rec", use_container_width=True):
                _ir_a("recurrentes")
            recs = db.listar_recurrentes(uid, solo_activos=True)[:3]
            if not recs:
                st.caption("No tienes pagos recurrentes programados.")
            else:
                for r in recs:
                    st.write(f"**{r['nombre']}** — ${r['monto']:,.2f} · {r['proximo_cobro']}")

        with st.container(border=True):
            m_h1, m_h2 = st.columns([2, 1])
            m_h1.subheader("Progreso de metas")
            if m_h2.button("Ver metas", key="ini_ver_metas", use_container_width=True):
                _ir_a("metas")
            metas = db.listar_metas(uid)[:3]
            if not metas:
                st.caption("Crea tu primera meta de ahorro para seguir tu avance.")
            else:
                for m in metas:
                    pct = min(1.0, m["monto_ahorrado"] / m["monto_objetivo"]) if m["monto_objetivo"] > 0 else 0.0
                    st.write(f"**{m['nombre']}** (${m['monto_ahorrado']:,.2f} / ${m['monto_objetivo']:,.2f})")
                    st.progress(pct)