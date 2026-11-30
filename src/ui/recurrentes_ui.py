import calendar
import html
from datetime import date

import streamlit as st

from src.database import db
from src.ui import contexto

FRECUENCIAS = ["mensual", "quincenal", "semanal", "anual"]
FACTOR_MENSUAL = {"semanal": 4.33, "quincenal": 2.0, "mensual": 1.0, "anual": 1 / 12.0}


def _fecha(texto):
    try:
        return date.fromisoformat(str(texto)[:10])
    except ValueError:
        return date.today()


def _calendario_html(recurrentes):
    hoy = date.today()
    cal = calendar.monthcalendar(hoy.year, hoy.month)
    mes_str = hoy.strftime("%Y-%m")
    por_dia = {}
    for r in recurrentes:
        if not r.get("activo"):
            continue
        prox = str(r.get("proximo_cobro", ""))
        if prox.startswith(mes_str):
            dia = int(prox[8:10])
            por_dia.setdefault(dia, []).append(r["nombre"])
        elif r["frecuencia"] == "mensual":
            dia = min(int(r.get("dia_cobro") or 1), calendar.monthrange(hoy.year, hoy.month)[1])
            por_dia.setdefault(dia, []).append(r["nombre"])

    dias_sem = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    cabecera = "".join(
        f"<th style='padding:6px;text-align:center;color:#94A3B8;font-size:12px;'>{d}</th>"
        for d in dias_sem
    )
    filas = []
    for semana in cal:
        celdas = []
        for dia in semana:
            if dia == 0:
                celdas.append("<td style='padding:6px;'></td>")
            else:
                eventos = por_dia.get(dia, [])
                borde = "1px solid #D4AF37" if dia == hoy.day else "1px solid rgba(148,163,184,0.18)"
                fondo = "rgba(212,175,55,0.16)" if eventos else "rgba(18,39,74,0.45)"
                etq = (
                    f"<div style='font-size:10px;color:#D4AF37;margin-top:2px;'>{html.escape(eventos[0][:12])}</div>"
                    if eventos
                    else ""
                )
                celdas.append(
                    f"<td style='padding:6px;border:{borde};border-radius:8px;background:{fondo};vertical-align:top;height:52px;'>"
                    f"<div style='font-weight:600;font-size:12px;'>{dia}</div>{etq}</td>"
                )
        filas.append(f"<tr>{''.join(celdas)}</tr>")

    return (
        "<table style='width:100%;border-collapse:separate;border-spacing:4px;'>"
        f"<thead><tr>{cabecera}</tr></thead><tbody>{''.join(filas)}</tbody></table>"
    )


def mostrar_seccion_recurrentes(id_usuario):
    aviso = st.session_state.pop("rec_aviso", None)
    if aviso:
        st.toast(aviso)

    st.subheader("Pagos recurrentes y suscripciones")
    recurrentes = db.listar_recurrentes(id_usuario)
    activos = [r for r in recurrentes if r.get("activo")]
    compromiso_mensual = sum(float(r["monto"]) * FACTOR_MENSUAL.get(r["frecuencia"], 1.0) for r in activos)
    automaticos = sum(1 for r in activos if r.get("auto_generar"))

    c1, c2, c3 = st.columns(3)
    with c1:
        with st.container(border=True):
            st.metric("Pagos activos", len(activos))
    with c2:
        with st.container(border=True):
            st.metric("Carga mensual estimada", f"${compromiso_mensual:,.2f}")
    with c3:
        with st.container(border=True):
            st.metric("Automáticos", f"{automaticos} de {len(activos)}")

    cats = db.listar_categorias(contexto.tipo_cuenta())
    cat_ids = {c["nombre"]: c["id"] for c in cats}
    cat_nombres = [c["nombre"] for c in cats]

    with st.container(border=True):
        st.markdown("**Programar pago recurrente**")
        with st.form("form_recurrente", border=False):
            nombre = st.text_input("Nombre del pago", placeholder="Ej. Internet, Alquiler, Netflix")
            r1, r2, r3 = st.columns(3)
            monto = r1.number_input("Monto (USD)", min_value=0.0, step=1.0, format="%.2f")
            cat = r2.selectbox("Categoría", cat_nombres)
            frec = r3.selectbox("Frecuencia", FRECUENCIAS)
            r4, r5 = st.columns(2)
            prox = r4.date_input("Próximo cobro", value=date.today())
            auto_gen = r5.checkbox("Registrar gasto automáticamente al vencer", value=False)
            enviar = st.form_submit_button("Guardar pago recurrente", type="primary")

        if enviar:
            ok, msg = db.crear_recurrente(
                id_usuario,
                nombre,
                monto,
                cat_ids[cat],
                frecuencia=frec,
                proximo_cobro=prox.isoformat(),
                auto_generar=auto_gen,
                tipo_cuenta=contexto.tipo_cuenta(),
            )
            if ok:
                st.session_state["rec_aviso"] = msg
                st.rerun()
            else:
                st.error(msg)

    tab_lista, tab_cal = st.tabs(["Mis pagos programados", "Calendario del mes"])

    with tab_lista:
        if not recurrentes:
            with st.container(border=True):
                st.markdown("**Sin pagos recurrentes**")
                st.write("Agrega tus servicios fijos, suscripciones o alquiler para no olvidarlos.")
        else:
            for r in recurrentes:
                estado = "Activo" if r["activo"] else "Pausado"
                modo = "Automático" if r["auto_generar"] else "Confirmación manual"
                with st.container(border=True):
                    top_i, top_b = st.columns([3.5, 2.5])
                    with top_i:
                        st.markdown(
                            f"**{r['nombre']}** — `${r['monto']:,.2f}` ({r['frecuencia']})\n\n"
                            f"<span style='font-size:12px;opacity:.8;'>{html.escape(r['categoria'])} · "
                            f"Próximo: {html.escape(str(r['proximo_cobro'])[:10])} · {modo} · {estado}</span>",
                            unsafe_allow_html=True,
                        )
                    with top_b:
                        a1, a2, a3, a4 = st.columns(4)
                        if a1.button("Cobrar", key=f"cob_r_{r['id']}", use_container_width=True):
                            ok_c, msg_c = db.registrar_cobro_recurrente(id_usuario, r["id"])
                            if ok_c:
                                st.session_state["rec_aviso"] = msg_c
                                st.rerun()
                        etq_pausa = "Pausar" if r["activo"] else "Activar"
                        if a2.button(etq_pausa, key=f"tog_r_{r['id']}", use_container_width=True):
                            ok_t, msg_t = db.alternar_recurrente(id_usuario, r["id"], not r["activo"])
                            if ok_t:
                                st.session_state["rec_aviso"] = msg_t
                                st.rerun()
                        if a3.button("Editar", key=f"ed_r_{r['id']}", use_container_width=True):
                            st.session_state["rec_edit_id"] = r["id"]
                        if a4.button("Borrar", key=f"del_r_{r['id']}", use_container_width=True):
                            ok_d, msg_d = db.borrar_recurrente(id_usuario, r["id"])
                            if ok_d:
                                st.session_state["rec_aviso"] = msg_d
                                st.rerun()

                if st.session_state.get("rec_edit_id") == r["id"]:
                    with st.container(border=True):
                        with st.form(f"form_ed_rec_{r['id']}", border=False):
                            nn = st.text_input("Nombre", value=r["nombre"])
                            e1, e2, e3 = st.columns(3)
                            nm = e1.number_input("Monto", min_value=0.01, value=float(r["monto"]), step=1.0, format="%.2f")
                            idx_c = cat_nombres.index(r["categoria"]) if r["categoria"] in cat_nombres else 0
                            nc = e2.selectbox("Categoría", cat_nombres, index=idx_c)
                            idx_f = FRECUENCIAS.index(r["frecuencia"]) if r["frecuencia"] in FRECUENCIAS else 0
                            nf = e3.selectbox("Frecuencia", FRECUENCIAS, index=idx_f)
                            e4, e5 = st.columns(2)
                            np = e4.date_input("Próximo cobro", value=_fecha(r["proximo_cobro"]))
                            na = e5.checkbox("Automático", value=bool(r["auto_generar"]))
                            s1, s2 = st.columns(2)
                            ok_ed = s1.form_submit_button("Guardar", type="primary")
                            can_ed = s2.form_submit_button("Cancelar")
                        if can_ed:
                            st.session_state.pop("rec_edit_id", None)
                            st.rerun()
                        if ok_ed:
                            ok_u, msg_u = db.actualizar_recurrente(
                                id_usuario, r["id"], nn, nm, cat_ids[nc], nf, np.isoformat(), na
                            )
                            if ok_u:
                                st.session_state.pop("rec_edit_id", None)
                                st.session_state["rec_aviso"] = msg_u
                                st.rerun()

    with tab_cal:
        st.markdown(f"**Cobros del mes {date.today().strftime('%Y-%m')}**")
        st.markdown(_calendario_html(recurrentes), unsafe_allow_html=True)