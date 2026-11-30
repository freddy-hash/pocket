import html
import re
from datetime import date

import streamlit as st

from src.analytics import inteligencia
from src.database import db
from src.ui import contexto
from src.utils.validaciones import validar_fecha_iso, validar_monto

VERDE = "#10B981"
AMARILLO = "#F59E0B"
ROJO = "#EF4444"


def _validar_mes_aaaamm(mes_str: str) -> tuple[bool, str]:
    mes_limpio = (mes_str or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}", mes_limpio):
        return False, "El mes debe tener el formato AAAA-MM (ejemplo: 2026-11)."
    ok_fecha, _ = validar_fecha_iso(f"{mes_limpio}-01")
    if not ok_fecha:
        return False, "El mes ingresado no es válido (usa formato AAAA-MM)."
    return True, mes_limpio


def _obtener_gasto_categoria_mes(id_usuario: int, id_categoria: int, categoria_nombre: str, mes: str) -> float:
    try:
        gastos = db.listar_gastos(id_usuario)
    except Exception:
        return 0.0
    if not gastos:
        return 0.0

    total = 0.0
    for g in gastos:
        fecha_gasto = str(g.get("fecha", ""))
        if not fecha_gasto.startswith(mes):
            continue
        coincide_cat = False
        if "id_categoria" in g and g["id_categoria"] is not None:
            coincide_cat = g["id_categoria"] == id_categoria
        if not coincide_cat and "categoria" in g and g["categoria"] is not None:
            coincide_cat = str(g["categoria"]).strip().lower() == categoria_nombre.strip().lower()
        if coincide_cat:
            try:
                total += float(g.get("monto", 0.0) or 0.0)
            except (TypeError, ValueError):
                continue
    return round(total, 2)


def _obtener_meses_disponibles(id_usuario: int, mes_actual: str) -> list[str]:
    meses = {mes_actual}
    try:
        for p in db.listar_presupuestos(id_usuario):
            m = str(p.get("mes", "")).strip()
            if re.fullmatch(r"\d{4}-\d{2}", m):
                meses.add(m)
    except Exception:
        pass
    return sorted(meses, reverse=True)


def _color(porcentaje: float) -> str:
    if porcentaje >= 100.0:
        return ROJO
    if porcentaje >= 80.0:
        return AMARILLO
    return VERDE


def _barra(porcentaje: float, color: str) -> str:
    ancho = min(max(porcentaje, 0.0), 100.0)
    return (
        '<div style="background:rgba(128,128,128,.25);border-radius:999px;height:12px;'
        'overflow:hidden;margin:.5rem 0;">'
        '<div style="width:' + f"{ancho:.1f}" + '%;height:100%;border-radius:999px;background:'
        + color + ';transition:width .6s ease;"></div></div>'
    )


def _insignia(texto: str, color: str) -> str:
    return (
        '<span style="background:' + color + '33;color:' + color + ';border:1px solid ' + color
        + ';padding:.15rem .7rem;border-radius:999px;font-size:.75rem;font-weight:600;'
        'white-space:nowrap;">' + html.escape(texto) + "</span>"
    )


def mostrar_seccion_presupuestos(id_usuario: int):
    aviso = st.session_state.pop("pres_aviso", None)
    if aviso:
        st.toast(aviso)

    st.subheader(contexto.t("pres_titulo"))

    tab_crear, tab_listar = st.tabs([contexto.t("pres_tab1"), contexto.t("pres_tab2")])
    categorias = db.listar_categorias(contexto.tipo_cuenta())
    cat_dict = {cat["nombre"]: cat["id"] for cat in categorias}
    mes_actual = date.today().strftime("%Y-%m")

    with tab_crear:
        with st.container(border=True):
            with st.form("form_presupuesto", border=False):
                if cat_dict:
                    categoria_nombre = st.selectbox("Categoría", list(cat_dict.keys()))
                else:
                    st.warning("No hay categorías disponibles.")
                    categoria_nombre = None

                limite_input = st.number_input(contexto.t("pres_limite"), min_value=0.0, step=10.0, format="%.2f")
                mes_input = st.text_input("Mes (AAAA-MM)", value=mes_actual)
                enviar = st.form_submit_button("Guardar presupuesto", type="primary")

        if enviar:
            if not categoria_nombre:
                st.error("Selecciona una categoría válida.")
                return
            ok_monto, res_monto = validar_monto(limite_input)
            if not ok_monto:
                st.error(res_monto)
                return
            ok_mes, res_mes = _validar_mes_aaaamm(mes_input)
            if not ok_mes:
                st.error(res_mes)
                return

            id_cat = cat_dict.get(categoria_nombre)
            ok, mensaje = db.guardar_presupuesto(
                id_usuario=id_usuario,
                id_categoria=id_cat,
                limite=res_monto,
                mes=res_mes,
            )
            if ok:
                inteligencia.evaluar_alertas(id_usuario)
                st.session_state["pres_aviso"] = mensaje
                st.rerun()
            else:
                st.error(mensaje)

        a1, a2 = st.columns(2)
        with a1:
            if st.button("Copiar presupuestos del mes anterior", use_container_width=True, key="btn_copy_prev_pres"):
                ok_c, msg_c = db.copiar_presupuestos_mes_anterior(id_usuario, mes_actual)
                if ok_c:
                    st.session_state["pres_aviso"] = msg_c
                    st.rerun()
                else:
                    st.info(msg_c)
        with a2:
            if st.button("Sugerir límites según tu historial", use_container_width=True, key="btn_sug_limites"):
                st.session_state["mostrar_sug_pres"] = not st.session_state.get("mostrar_sug_pres", False)

        if st.session_state.get("mostrar_sug_pres"):
            sugerencias = db.sugerir_limites_presupuesto(id_usuario, contexto.tipo_cuenta())
            if not sugerencias:
                st.info("Aún no hay suficientes gastos en los últimos 3 meses para calcular sugerencias.")
            else:
                with st.container(border=True):
                    st.markdown("**Límites sugeridos (promedio 3 meses + 10% de margen)**")
                    for s in sugerencias:
                        sc1, sc2 = st.columns([3.5, 1.5])
                        sc1.write(
                            f"**{s['categoria']}** — Promedio: ${s['promedio_mensual']:,.2f} · Sugerido: **${s['limite_sugerido']:,.2f}**"
                        )
                        if sc2.button("Aplicar", key=f"apl_sug_{s['id_categoria']}", use_container_width=True):
                            ok_a, msg_a = db.guardar_presupuesto(
                                id_usuario, s["id_categoria"], s["limite_sugerido"], mes_actual
                            )
                            if ok_a:
                                st.session_state["pres_aviso"] = f"Aplicado a {s['categoria']}"
                                st.rerun()

    with tab_listar:
        meses_opciones = _obtener_meses_disponibles(id_usuario, mes_actual)
        col_sel, col_custom = st.columns([2, 2])
        with col_sel:
            mes_seleccionado = st.selectbox(
                "Selecciona el mes a consultar",
                options=meses_opciones,
                index=meses_opciones.index(mes_actual) if mes_actual in meses_opciones else 0,
            )
        with col_custom:
            mes_manual = st.text_input("O escribe otro mes (AAAA-MM)", value="", placeholder="Ej. 2026-12")

        mes_a_mostrar = mes_seleccionado
        if mes_manual.strip():
            ok_m, mes_validado = _validar_mes_aaaamm(mes_manual)
            if not ok_m:
                st.warning(mes_validado)
            else:
                mes_a_mostrar = mes_validado

        presupuestos = db.listar_presupuestos(id_usuario, mes=mes_a_mostrar)

        if not presupuestos:
            with st.container(border=True):
                st.markdown(f"**Sin presupuestos en {mes_a_mostrar}**")
                st.write("Establece uno en la pestaña de al lado o copia los del mes anterior.")
            return

        filas = []
        for p in presupuestos:
            cat_nombre = p.get("categoria", "Sin categoría")
            id_cat = p.get("id_categoria")
            limite = float(p.get("limite", 0.0) or 0.0)
            gastado = _obtener_gasto_categoria_mes(id_usuario, id_cat, cat_nombre, mes_a_mostrar)
            filas.append((p, cat_nombre, limite, gastado))

        total_limite = sum(f[2] for f in filas)
        total_gastado = sum(f[3] for f in filas)
        disponible = total_limite - total_gastado

        c1, c2, c3 = st.columns(3)
        with c1:
            with st.container(border=True):
                st.metric("Presupuestado", f"${total_limite:,.2f}")
        with c2:
            with st.container(border=True):
                st.metric("Gastado", f"${total_gastado:,.2f}")
        with c3:
            with st.container(border=True):
                texto_disp = f"${disponible:,.2f}" if disponible >= 0 else f"-${abs(disponible):,.2f}"
                st.metric("Disponible", texto_disp)

        for p, cat_nombre, limite, gastado in filas:
            porcentaje = (gastado / limite * 100.0) if limite > 0 else 0.0
            color = _color(porcentaje)

            if porcentaje >= 100.0:
                insignia = _insignia("Alerta 100%: límite alcanzado o superado", ROJO)
            elif porcentaje >= 80.0:
                insignia = _insignia("Alerta 80%: cerca del límite", AMARILLO)
            else:
                insignia = _insignia("Vas bien", VERDE)

            with st.container(border=True):
                col_info, col_btn = st.columns([5, 1])
                with col_info:
                    st.markdown(
                        '<div style="display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap;">'
                        '<div style="font-size:1.1rem;font-weight:600;">' + html.escape(str(cat_nombre)) + "</div>"
                        + insignia + "</div>",
                        unsafe_allow_html=True,
                    )
                with col_btn:
                    if st.button("Eliminar", key=f"del_pres_{mes_a_mostrar}_{p['id']}"):
                        ok, mensaje = db.borrar_presupuesto(id_usuario, p["id"])
                        if ok:
                            st.session_state["pres_aviso"] = mensaje
                            st.rerun()
                        else:
                            st.error(mensaje)

                st.markdown(_barra(porcentaje, color), unsafe_allow_html=True)
                st.markdown(
                    '<div style="font-size:.9rem;opacity:.85;">Gastado &#36;' + f"{gastado:,.2f}"
                    + " de &#36;" + f"{limite:,.2f}" + " · " + f"{porcentaje:.1f}" + "%</div>",
                    unsafe_allow_html=True,
                )