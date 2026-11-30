import html
from datetime import date

import plotly.graph_objects as go
import streamlit as st

from src.database import db, perfil
from src.ui import contexto

DORADO = "#D4AF37"
AZUL = "#3B82F6"
VERDE = "#10B981"
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def _mes(fecha):
    return str(fecha)[:7]


def _clave_valida(clave):
    return len(clave) == 7 and clave[:4].isdigit() and clave[5:7].isdigit() and 1 <= int(clave[5:7]) <= 12


def _guardar_venta(id_usuario):
    ok, mensaje = db.registrar_ingreso(
        id_usuario,
        st.session_state["venta_monto"],
        st.session_state["venta_descripcion"],
        st.session_state["venta_fecha"].isoformat(),
    )
    st.session_state["venta_resultado"] = (ok, mensaje)
    if ok:
        st.session_state["venta_monto"] = 0.0
        st.session_state["venta_descripcion"] = ""
        st.session_state["venta_fecha"] = date.today()


def _mostrar_resumen(ingresos, gastos):
    actual = date.today().strftime("%Y-%m")
    ventas = sum(i["monto"] for i in ingresos if _mes(i["fecha"]) == actual)
    egresos = sum(g["monto"] for g in gastos if _mes(g["fecha"]) == actual)
    ganancia = ventas - egresos
    margen = ganancia / ventas * 100 if ventas > 0 else None

    texto_ganancia = f"${ganancia:,.2f}" if ganancia >= 0 else f"-${abs(ganancia):,.2f}"
    c1, c2, c3 = st.columns(3)
    with c1:
        with st.container(border=True):
            st.metric("Ventas del mes", f"${ventas:,.2f}")
    with c2:
        with st.container(border=True):
            st.metric("Gastos del mes", f"${egresos:,.2f}")
    with c3:
        with st.container(border=True):
            st.metric(
                "Ganancia del mes",
                texto_ganancia,
                delta=f"{margen:.0f}% de margen" if margen is not None else None,
            )


def _figura(ingresos, gastos):
    ventas, egresos = {}, {}
    for i in ingresos:
        k = _mes(i["fecha"])
        if _clave_valida(k):
            ventas[k] = ventas.get(k, 0.0) + i["monto"]
    for g in gastos:
        k = _mes(g["fecha"])
        if _clave_valida(k):
            egresos[k] = egresos.get(k, 0.0) + g["monto"]

    claves = sorted(set(ventas) | set(egresos))[-6:]
    etiquetas = [MESES[int(c[5:7]) - 1] + " " + c[2:4] for c in claves]
    v = [ventas.get(c, 0.0) for c in claves]
    e = [egresos.get(c, 0.0) for c in claves]
    ganancia = [a - b for a, b in zip(v, e)]

    figura = go.Figure()
    figura.add_bar(x=etiquetas, y=v, name="Ventas", marker_color=DORADO)
    figura.add_bar(x=etiquetas, y=e, name="Gastos", marker_color=AZUL)
    figura.add_scatter(x=etiquetas, y=ganancia, name="Ganancia", mode="lines+markers",
                       line=dict(color=VERDE, width=3))
    figura.update_layout(
        barmode="group",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=10, b=10, l=10, r=10),
        height=380,
        legend=dict(orientation="h", y=-0.15),
        yaxis=dict(showgrid=False),
        xaxis=dict(showgrid=False),
    )
    return figura


def _tarjeta(i):
    descripcion = html.escape(str(i["descripcion"]))
    fecha = html.escape(str(i["fecha"])[:10])
    return (
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:1rem;'
        'margin-bottom:.6rem;padding:.8rem 1rem;border-radius:14px;'
        'background:rgba(128,128,128,.12);border-left:6px solid ' + VERDE + ';">'
        '<div><div style="font-weight:600;">' + descripcion + "</div>"
        '<div style="font-size:.8rem;opacity:.75;">' + fecha + "</div></div>"
        '<div style="font-size:1.2rem;font-weight:700;white-space:nowrap;color:' + VERDE + ';">+&#36;'
        + f"{i['monto']:,.2f}" + "</div></div>"
    )


def mostrar_negocio(id_usuario):
    aviso = st.session_state.pop("venta_aviso", None)
    if aviso:
        st.toast(aviso, icon="✅")

    ingresos = db.listar_ingresos(id_usuario)
    todos = db.listar_gastos(id_usuario)
    gastos = [g for g in todos if g["categoria"] != perfil.CATEGORIA_AJENA]
    ajenos = len(todos) - len(gastos)

    st.subheader(contexto.nombre_negocio())
    tipo = contexto.tipo_negocio()
    if tipo:
        st.caption(tipo)
    _mostrar_resumen(ingresos, gastos)
    if ajenos:
        st.caption(f"{ajenos} gasto(s) ajeno(s) al negocio no se descuentan de tu ganancia.")

    st.subheader("Registrar venta")
    st.session_state.setdefault("venta_monto", 0.0)
    st.session_state.setdefault("venta_descripcion", "")
    st.session_state.setdefault("venta_fecha", date.today())

    with st.container(border=True):
        st.text_input("Descripción de la venta", key="venta_descripcion")
        col1, col2 = st.columns(2)
        with col1:
            st.number_input("Monto (USD)", min_value=0.0, step=0.5, format="%.2f", key="venta_monto")
        with col2:
            st.date_input("Fecha", key="venta_fecha")
        st.button("Guardar venta", on_click=_guardar_venta, args=(id_usuario,))

    resultado = st.session_state.pop("venta_resultado", None)
    if resultado:
        ok, mensaje = resultado
        if ok:
            st.toast(mensaje, icon="✅")
            ingresos = db.listar_ingresos(id_usuario)
        else:
            st.error(mensaje)

    st.subheader("Ventas y ganancia mes a mes")
    if not ingresos and not gastos:
        with st.container(border=True):
            st.markdown("**Aún no hay datos**")
            st.write("Registra una venta o un gasto para ver tu gráfico.")
    else:
        st.plotly_chart(_figura(ingresos, gastos), use_container_width=True)

    st.subheader("Mis ventas")
    if not ingresos:
        with st.container(border=True):
            st.markdown("**Aún no hay ventas**")
            st.write("Registra tu primera venta arriba y aparecerá aquí.")
        return

    with st.container(height=380, border=False):
        for i in ingresos:
            st.markdown(_tarjeta(i), unsafe_allow_html=True)

    with st.expander("Eliminar una venta"):
        opciones = {f"{i['fecha']} · {i['descripcion']} · ${i['monto']:,.2f}": i["id"] for i in ingresos[:30]}
        elegida = st.selectbox("Venta", list(opciones.keys()))
        if st.button("Eliminar venta"):
            ok, mensaje = db.borrar_ingreso(id_usuario, opciones[elegida])
            if ok:
                st.session_state["venta_aviso"] = mensaje
                st.rerun()
            else:
                st.error(mensaje)