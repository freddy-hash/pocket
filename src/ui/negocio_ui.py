import html
from datetime import date, timedelta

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
        categoria="Venta de productos",
        tipo_cuenta="negocio",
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
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        with st.container(border=True):
            st.metric("Ventas del mes", f"${ventas:,.2f}")
    with c2:
        with st.container(border=True):
            st.metric("Gastos operativos", f"${egresos:,.2f}")
    with c3:
        with st.container(border=True):
            st.metric(
                "Ganancia del mes",
                texto_ganancia,
                delta=f"{margen:.0f}% de margen" if margen is not None else None,
            )
    with c4:
        with st.container(border=True):
            if egresos == 0:
                st.metric("Punto de equilibrio", "Sin gastos")
            elif ventas >= egresos:
                st.metric("Punto de equilibrio", "Alcanzado", delta=f"+${ventas - egresos:,.2f}")
            else:
                st.metric("Falta para equilibrio", f"${egresos - ventas:,.2f}")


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
    figura.add_scatter(
        x=etiquetas, y=ganancia, name="Ganancia", mode="lines+markers", line=dict(color=VERDE, width=3)
    )
    figura.update_layout(
        barmode="group",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#94A3B8"),
        margin=dict(t=10, b=10, l=10, r=10),
        height=370,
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
        '<div style="font-size:1.15rem;font-weight:700;white-space:nowrap;color:' + VERDE + ';">+&#36;'
        + f"{i['monto']:,.2f}"
        + "</div></div>"
    )


def mostrar_negocio(id_usuario):
    aviso = st.session_state.pop("venta_aviso", None)
    if aviso:
        st.toast(aviso)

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
        st.info(f"{ajenos} gasto(s) marcado(s) como ajenos al negocio no se descuentan de tu ganancia.")

    tab_resumen, tab_fiado, tab_pagar = st.tabs(
        ["Ventas y ganancia", "Cuentas por cobrar (fiado)", "Cuentas por pagar"]
    )

    with tab_resumen:
        st.markdown("**Registrar venta rápida**")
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
            st.button("Guardar venta", type="primary", on_click=_guardar_venta, args=(id_usuario,))

        resultado = st.session_state.pop("venta_resultado", None)
        if resultado:
            ok, mensaje = resultado
            if ok:
                st.toast(mensaje)
                ingresos = db.listar_ingresos(id_usuario)
            else:
                st.error(mensaje)

        col_graf, col_top = st.columns([1.8, 1])
        with col_graf:
            st.markdown("**Ventas y ganancia mes a mes**")
            if not ingresos and not gastos:
                with st.container(border=True):
                    st.write("Registra una venta o gasto para ver tu gráfico.")
            else:
                st.plotly_chart(_figura(ingresos, gastos), use_container_width=True)

        with col_top:
            st.markdown("**Conceptos más vendidos**")
            ranking = {}
            for i in ingresos:
                k = str(i["descripcion"]).strip()
                ranking[k] = ranking.get(k, 0.0) + float(i["monto"])
            top_items = sorted(ranking.items(), key=lambda x: x[1], reverse=True)[:5]
            with st.container(border=True):
                if not top_items:
                    st.write("Aún no hay ventas registradas.")
                else:
                    for idx, (nombre_p, total_p) in enumerate(top_items, start=1):
                        st.write(f"{idx}. **{nombre_p}** — `${total_p:,.2f}`")

        st.markdown("**Últimas ventas**")
        if not ingresos:
            with st.container(border=True):
                st.write("Aún no hay ventas.")
        else:
            with st.container(height=340, border=False):
                for i in ingresos[:40]:
                    st.markdown(_tarjeta(i), unsafe_allow_html=True)

            with st.expander("Eliminar una venta"):
                opciones = {
                    f"{i['fecha']} · {i['descripcion']} · ${i['monto']:,.2f}": i["id"]
                    for i in ingresos[:30]
                }
                elegida = st.selectbox("Venta", list(opciones.keys()))
                if st.button("Eliminar venta"):
                    ok, mensaje = db.borrar_ingreso(id_usuario, opciones[elegida])
                    if ok:
                        st.session_state["venta_aviso"] = mensaje
                        st.rerun()
                    else:
                        st.error(mensaje)

    with tab_fiado:
        cuentas_c = db.listar_cuentas_cobrar(id_usuario)
        pendiente_c = sum(c["monto"] for c in cuentas_c if not c["pagada"])
        st.metric("Total pendiente por cobrar", f"${pendiente_c:,.2f}")

        with st.container(border=True):
            with st.form("form_cuenta_cobrar", border=False):
                cc1, cc2 = st.columns(2)
                cli = cc1.text_input("Cliente", placeholder="Ej. Doña Carmen")
                conc = cc2.text_input("Concepto", placeholder="Ej. Pedido de camisas")
                cc3, cc4 = st.columns(2)
                m_c = cc3.number_input("Monto (USD)", min_value=0.0, step=1.0, format="%.2f")
                v_c = cc4.date_input("Fecha de cobro", value=date.today() + timedelta(days=15))
                ok_fc = st.form_submit_button("Registrar cuenta por cobrar", type="primary")
            if ok_fc:
                ok, msg = db.crear_cuenta_cobrar(id_usuario, cli, conc, m_c, v_c.isoformat())
                if ok:
                    st.session_state["venta_aviso"] = msg
                    st.rerun()
                else:
                    st.error(msg)

        for c in cuentas_c:
            with st.container(border=True):
                r1, r2 = st.columns([4, 1.8])
                estado_txt = f"Cobrada el {c['fecha_pago']}" if c["pagada"] else f"Vence: {c['fecha_vencimiento']}"
                r1.write(f"**{c['cliente']}** — {c['concepto']} · `${c['monto']:,.2f}` ({estado_txt})")
                b1, b2 = r2.columns(2)
                if not c["pagada"]:
                    if b1.button("Cobrar", key=f"cob_cc_{c['id']}", type="primary", use_container_width=True):
                        ok_m, msg_m = db.marcar_cuenta_cobrar_pagada(id_usuario, c["id"], registrar_como_venta=True)
                        if ok_m:
                            st.session_state["venta_aviso"] = msg_m
                            st.rerun()
                if b2.button("Borrar", key=f"del_cc_{c['id']}", use_container_width=True):
                    db.borrar_cuenta_cobrar(id_usuario, c["id"])
                    st.rerun()

    with tab_pagar:
        cuentas_p = db.listar_cuentas_pagar(id_usuario)
        pendiente_p = sum(p["monto"] for p in cuentas_p if not p["pagada"])
        st.metric("Total pendiente por pagar a proveedores", f"${pendiente_p:,.2f}")

        with st.container(border=True):
            with st.form("form_cuenta_pagar", border=False):
                cp1, cp2 = st.columns(2)
                prov = cp1.text_input("Proveedor", placeholder="Ej. Distribuidora Central")
                conc_p = cp2.text_input("Concepto", placeholder="Ej. Lote de mercadería")
                cp3, cp4 = st.columns(2)
                m_p = cp3.number_input("Monto (USD)", min_value=0.0, step=1.0, format="%.2f")
                v_p = cp4.date_input("Fecha límite de pago", value=date.today() + timedelta(days=15))
                ok_fp = st.form_submit_button("Registrar cuenta por pagar", type="primary")
            if ok_fp:
                ok, msg = db.crear_cuenta_pagar(id_usuario, prov, conc_p, m_p, v_p.isoformat())
                if ok:
                    st.session_state["venta_aviso"] = msg
                    st.rerun()
                else:
                    st.error(msg)

        for p in cuentas_p:
            with st.container(border=True):
                r1, r2 = st.columns([4, 1.8])
                estado_txt = f"Pagada el {p['fecha_pago']}" if p["pagada"] else f"Vence: {p['fecha_vencimiento']}"
                r1.write(f"**{p['proveedor']}** — {p['concepto']} · `${p['monto']:,.2f}` ({estado_txt})")
                b1, b2 = r2.columns(2)
                if not p["pagada"]:
                    if b1.button("Pagar", key=f"pag_cp_{p['id']}", type="primary", use_container_width=True):
                        ok_m, msg_m = db.marcar_cuenta_pagar_pagada(id_usuario, p["id"])
                        if ok_m:
                            st.session_state["venta_aviso"] = msg_m
                            st.rerun()
                if b2.button("Borrar", key=f"del_cp_{p['id']}", use_container_width=True):
                    db.borrar_cuenta_pagar(id_usuario, p["id"])
                    st.rerun()