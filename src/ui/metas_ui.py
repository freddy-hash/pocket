import html
import math
from datetime import date, timedelta

import streamlit as st

from src.analytics import inteligencia
from src.database import db
from src.ui import contexto
from src.utils.validaciones import validar_monto, validar_texto_no_vacio

DORADO = "#D4AF37"
VERDE = "#10B981"


def _barra(porcentaje: float, color: str) -> str:
    ancho = min(max(porcentaje, 0.0), 100.0)
    return (
        '<div style="background:rgba(128,128,128,.25);border-radius:999px;height:14px;'
        'overflow:hidden;margin:.5rem 0;">'
        '<div style="width:' + f"{ancho:.1f}" + '%;height:100%;border-radius:999px;background:'
        + color + ';transition:width .6s ease;"></div></div>'
    )


def _encabezado(nombre: str, porcentaje: float, completa: bool) -> str:
    color = VERDE if completa else DORADO
    insignia = ""
    if completa:
        insignia = (
            '<span style="background:' + VERDE + '33;color:' + VERDE + ';border:1px solid ' + VERDE
            + ';padding:.15rem .7rem;border-radius:999px;font-size:.75rem;font-weight:600;'
            'margin-left:.6rem;">Meta completada</span>'
        )
    return (
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:1rem;">'
        '<div style="font-size:1.1rem;font-weight:600;">' + html.escape(str(nombre)) + insignia + "</div>"
        '<div style="font-size:1.8rem;font-weight:700;color:' + color + ';">' + f"{porcentaje:.0f}" + "%</div></div>"
    )


def _aporte_semanal_sugerido(faltan: float, fecha_limite: str) -> str:
    if faltan <= 0 or not fecha_limite:
        return ""
    try:
        limite = date.fromisoformat(str(fecha_limite)[:10])
    except ValueError:
        return ""
    dias = (limite - date.today()).days
    if dias <= 0:
        return f" · Fecha límite ({fecha_limite}) alcanzada"
    semanas = max(1, math.ceil(dias / 7.0))
    cuota = faltan / semanas
    return f" · Fecha límite: {fecha_limite} · Aporte semanal recomendado: ${cuota:,.2f}"


def mostrar_seccion_metas(id_usuario: int):
    if st.session_state.pop("meta_festejo", False):
        st.balloons()
    aviso = st.session_state.pop("meta_aviso", None)
    if aviso:
        st.toast(aviso)

    st.subheader(contexto.t("meta_titulo"))
    tab_crear, tab_listar = st.tabs([contexto.t("meta_tab1"), contexto.t("meta_tab2")])

    with tab_crear:
        with st.container(border=True):
            usar_fecha = st.checkbox("Definir fecha límite opcional para calcular aporte semanal", value=False)
            with st.form("form_meta", border=False):
                nombre = st.text_input(contexto.t("meta_nombre"))
                col_a, col_b = st.columns(2)
                with col_a:
                    monto_objetivo = st.number_input("Monto objetivo ($)", min_value=1.0, step=50.0, format="%.2f")
                with col_b:
                    ahorro_inicial = st.number_input(contexto.t("meta_inicial"), min_value=0.0, step=10.0, format="%.2f")
                fecha_lim = ""
                if usar_fecha:
                    f_sel = st.date_input("Fecha límite", value=date.today() + timedelta(days=90))
                    fecha_lim = f_sel.isoformat()
                enviar = st.form_submit_button("Guardar meta", type="primary")

        if enviar:
            ok_nombre, nombre_limpio = validar_texto_no_vacio(nombre, "El nombre de la meta")
            if not ok_nombre:
                st.error(nombre_limpio)
                return

            ok_objetivo, objetivo_validado = validar_monto(monto_objetivo)
            if not ok_objetivo:
                st.error(objetivo_validado)
                return

            inicial_validado = 0.0
            if float(ahorro_inicial) > 0.0:
                ok_inicial, res_inicial = validar_monto(ahorro_inicial)
                if not ok_inicial:
                    st.error(res_inicial)
                    return
                inicial_validado = float(res_inicial)

            ok, mensaje = db.crear_meta(
                id_usuario=id_usuario,
                nombre=nombre_limpio,
                monto_objetivo=float(objetivo_validado),
                fecha_limite=fecha_lim,
            )
            if not ok:
                st.error(mensaje)
                return

            if inicial_validado > 0.0:
                metas_actuales = db.listar_metas(id_usuario)
                if metas_actuales:
                    meta_creada = metas_actuales[-1]
                    db.abonar_meta(id_usuario, meta_creada["id"], inicial_validado, nota="Aporte inicial")

            st.session_state["meta_aviso"] = mensaje
            st.rerun()

    with tab_listar:
        metas = db.listar_metas(id_usuario)
        if not metas:
            with st.container(border=True):
                st.markdown("**Aún no tienes metas**")
                st.write("Crea tu primera meta en la pestaña de al lado.")
            return

        total_ahorrado = sum(float(m.get("monto_ahorrado", 0.0) or 0.0) for m in metas)
        completadas = sum(
            1
            for m in metas
            if float(m.get("monto_objetivo", 0.0) or 0.0) > 0
            and float(m.get("monto_ahorrado", 0.0) or 0.0) >= float(m.get("monto_objetivo", 0.0) or 0.0)
        )

        c1, c2, c3 = st.columns(3)
        with c1:
            with st.container(border=True):
                st.metric("Metas activas", len(metas))
        with c2:
            with st.container(border=True):
                st.metric(contexto.t("meta_total"), f"${total_ahorrado:,.2f}")
        with c3:
            with st.container(border=True):
                st.metric("Completadas", completadas)

        for m in metas:
            ahorrado = float(m.get("monto_ahorrado", 0.0) or 0.0)
            objetivo = float(m.get("monto_objetivo", 0.0) or 0.0)
            porcentaje = (ahorrado / objetivo * 100.0) if objetivo > 0 else 0.0
            completa = objetivo > 0 and ahorrado >= objetivo
            faltan = max(objetivo - ahorrado, 0.0)
            color = VERDE if completa else DORADO
            texto_semanal = _aporte_semanal_sugerido(faltan, m.get("fecha_limite", ""))

            with st.container(border=True):
                st.markdown(_encabezado(m["nombre"], porcentaje, completa), unsafe_allow_html=True)
                st.markdown(_barra(porcentaje, color), unsafe_allow_html=True)

                col1, col2 = st.columns([5, 1])
                with col1:
                    st.markdown(
                        '<div style="font-size:.9rem;opacity:.85;">' + html.escape(contexto.t("meta_progreso"))
                        + " &#36;" + f"{ahorrado:,.2f}"
                        + " de &#36;" + f"{objetivo:,.2f}" + " · Faltan &#36;" + f"{faltan:,.2f}"
                        + " · Creada " + html.escape(str(m["fecha_creacion"]))
                        + html.escape(texto_semanal)
                        + "</div>",
                        unsafe_allow_html=True,
                    )
                with col2:
                    if st.button("Eliminar", key=f"del_meta_{m['id']}"):
                        ok, mensaje = db.borrar_meta(id_usuario, m["id"])
                        if ok:
                            st.session_state["meta_aviso"] = mensaje
                            st.rerun()
                        else:
                            st.error(mensaje)

                with st.expander(f"Abonar o ver historial de '{m['nombre']}'"):
                    with st.form(f"form_abonar_{m['id']}", border=False):
                        f_m1, f_m2 = st.columns([1.2, 2])
                        monto_abono = f_m1.number_input(
                            "Monto a abonar ($)", min_value=0.1, step=5.0, format="%.2f", key=f"input_abono_{m['id']}"
                        )
                        nota_abono = f_m2.text_input("Nota opcional", value="Abono a meta", key=f"nota_abono_{m['id']}")
                        btn_abonar = st.form_submit_button("Confirmar abono", type="primary")

                    if btn_abonar:
                        ok_abono_val, abono_validado = validar_monto(monto_abono)
                        if not ok_abono_val:
                            st.error(abono_validado)
                        else:
                            ok_abono, msg_abono = db.abonar_meta(
                                id_usuario, m["id"], float(abono_validado), nota=nota_abono
                            )
                            if ok_abono:
                                inteligencia.evaluar_alertas(id_usuario)
                                if objetivo > 0 and ahorrado < objetivo and ahorrado + float(abono_validado) >= objetivo:
                                    st.session_state["meta_festejo"] = True
                                st.session_state["meta_aviso"] = msg_abono
                                st.rerun()
                            else:
                                st.error(msg_abono)

                    abonos = db.listar_abonos_meta(id_usuario, m["id"])
                    if abonos:
                        st.caption("Historial de abonos:")
                        for ab in abonos[:15]:
                            st.write(f"- {ab['fecha']} · **+${ab['monto']:,.2f}** · {ab['nota']}")