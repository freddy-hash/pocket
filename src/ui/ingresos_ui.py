import html
from datetime import date

import streamlit as st

from src.database import db
from src.ui import contexto

VERDE = "#10B981"


def _fecha(texto):
    try:
        return date.fromisoformat(str(texto)[:10])
    except ValueError:
        return date.today()


def mostrar_seccion_ingresos(id_usuario):
    aviso = st.session_state.pop("ing_aviso", None)
    if aviso:
        st.toast(aviso)

    es_neg = contexto.es_negocio()
    titulo = "Ventas e ingresos del negocio" if es_neg else "Ingresos personales"
    st.subheader(titulo)

    res = db.resumen_inicio(id_usuario)
    c1, c2, c3 = st.columns(3)
    with c1:
        with st.container(border=True):
            st.metric("Ingresos este mes" if not es_neg else "Ventas este mes", f"${res['ingresos_mes']:,.2f}")
    with c2:
        with st.container(border=True):
            st.metric("Gastos este mes", f"${res['gastos_mes']:,.2f}")
    with c3:
        with st.container(border=True):
            bal = res["balance_mes"]
            st.metric("Balance neto real", f"${bal:,.2f}" if bal >= 0 else f"-${abs(bal):,.2f}")

    categorias = db.CATEGORIAS_INGRESO_NEGOCIO if es_neg else db.CATEGORIAS_INGRESO_PERSONAL

    with st.container(border=True):
        st.markdown("**Registrar nuevo ingreso**" if not es_neg else "**Registrar nueva venta o ingreso**")
        with st.form("form_ingreso_nuevo", border=False):
            desc = st.text_input("Descripción", placeholder="Ej. Quincena / Venta de 3 camisas")
            f1, f2, f3 = st.columns(3)
            monto = f1.number_input("Monto (USD)", min_value=0.0, step=1.0, format="%.2f")
            fecha_ing = f2.date_input("Fecha", value=date.today())
            cat = f3.selectbox("Categoría", categorias)

            f4, f5 = st.columns(2)
            metodo = f4.selectbox("Método de pago", db.METODOS_PAGO)
            cliente = f5.text_input(
                "Cliente / origen (opcional)",
                placeholder="Ej. Cliente tienda o Empresa",
            )
            enviar = st.form_submit_button("Guardar ingreso", type="primary")

        if enviar:
            ok, msg = db.registrar_ingreso(
                id_usuario,
                monto,
                desc,
                fecha_ing.isoformat(),
                categoria=cat,
                metodo_pago=metodo,
                cliente=cliente,
                tipo_cuenta=contexto.tipo_cuenta(),
            )
            if ok:
                st.session_state["ing_aviso"] = msg
                st.rerun()
            else:
                st.error(msg)

    ingresos = db.listar_ingresos(id_usuario)
    st.subheader("Historial de ingresos" if not es_neg else "Historial de ventas e ingresos")
    if not ingresos:
        with st.container(border=True):
            st.markdown("**Aún no hay ingresos registrados**")
            st.write("Registra tu primer ingreso o venta arriba para calcular tu balance mensual real.")
        return

    meses = sorted({str(i["fecha"])[:7] for i in ingresos if len(str(i["fecha"])) >= 7}, reverse=True)
    fl1, fl2, fl3 = st.columns([2, 1.5, 1.2])
    q = fl1.text_input("Buscar ingreso", placeholder="Descripción o cliente...", key="filt_ing_txt").strip().lower()
    cat_f = fl2.selectbox("Categoría", ["Todas"] + categorias, key="filt_ing_cat")
    mes_f = fl3.selectbox("Mes", ["Todos"] + meses, key="filt_ing_mes")

    filtrados = ingresos
    if q:
        filtrados = [i for i in filtrados if q in i["descripcion"].lower() or q in str(i.get("cliente", "")).lower()]
    if cat_f != "Todas":
        filtrados = [i for i in filtrados if i.get("categoria") == cat_f]
    if mes_f != "Todos":
        filtrados = [i for i in filtrados if str(i["fecha"]).startswith(mes_f)]

    st.caption(f"{len(filtrados)} registros · Total ${sum(i['monto'] for i in filtrados):,.2f}")

    for item in filtrados[:60]:
        col_c, col_b = st.columns([5, 1.3])
        with col_c:
            extra = f" · {html.escape(item['cliente'])}" if item.get("cliente") else ""
            st.markdown(
                '<div style="display:flex;justify-content:space-between;align-items:center;gap:1rem;'
                'margin-bottom:.4rem;padding:.8rem 1rem;border-radius:14px;'
                'background:rgba(128,128,128,.12);border-left:6px solid ' + VERDE + ';">'
                '<div><div style="font-weight:600;">' + html.escape(item["descripcion"]) + "</div>"
                '<div style="font-size:.8rem;opacity:.75;">'
                + html.escape(item.get("categoria", "General"))
                + " · "
                + html.escape(item.get("metodo_pago", "Efectivo"))
                + extra
                + " · "
                + html.escape(str(item["fecha"])[:10])
                + "</div></div>"
                '<div style="font-size:1.15rem;font-weight:700;color:' + VERDE + ';white-space:nowrap;">+&#36;'
                + f"{item['monto']:,.2f}"
                + "</div></div>",
                unsafe_allow_html=True,
            )
        with col_b:
            b1, b2 = st.columns(2)
            if b1.button("Editar", key=f"ed_ing_{item['id']}", use_container_width=True):
                st.session_state["ing_edit_id"] = item["id"]
            if b2.button("Borrar", key=f"del_ing_{item['id']}", use_container_width=True):
                ok_d, msg_d = db.borrar_ingreso(id_usuario, item["id"])
                if ok_d:
                    st.session_state["ing_aviso"] = msg_d
                    st.rerun()

        if st.session_state.get("ing_edit_id") == item["id"]:
            with st.container(border=True):
                with st.form(f"form_ed_ing_{item['id']}", border=False):
                    nd = st.text_input("Descripción", value=item["descripcion"])
                    e1, e2, e3 = st.columns(3)
                    nm = e1.number_input("Monto (USD)", min_value=0.01, value=float(item["monto"]), step=1.0, format="%.2f")
                    nf = e2.date_input("Fecha", value=_fecha(item["fecha"]))
                    idx_c = categorias.index(item["categoria"]) if item.get("categoria") in categorias else 0
                    nc = e3.selectbox("Categoría", categorias, index=idx_c)
                    e4, e5 = st.columns(2)
                    idx_m = db.METODOS_PAGO.index(item["metodo_pago"]) if item.get("metodo_pago") in db.METODOS_PAGO else 0
                    nmet = e4.selectbox("Método de pago", db.METODOS_PAGO, index=idx_m)
                    ncli = e5.text_input("Cliente / origen", value=item.get("cliente", ""))
                    s1, s2 = st.columns(2)
                    ok_btn = s1.form_submit_button("Guardar cambios", type="primary")
                    can_btn = s2.form_submit_button("Cancelar")
                if can_btn:
                    st.session_state.pop("ing_edit_id", None)
                    st.rerun()
                if ok_btn:
                    ok_u, msg_u = db.actualizar_ingreso(
                        id_usuario, item["id"], nm, nd, nf.isoformat(), nc, nmet, ncli
                    )
                    if ok_u:
                        st.session_state.pop("ing_edit_id", None)
                        st.session_state["ing_aviso"] = msg_u
                        st.rerun()
                    else:
                        st.error(msg_u)