import html
from datetime import date

import streamlit as st

from src.analytics import inteligencia
from src.database import db
from src.ui import contexto, sugerencias

COLORES = {
    "Comida y bebida": "#D4AF37",
    "Transporte": "#3B82F6",
    "Servicios basicos": "#10B981",
    "Educación y materiales": "#A78BFA",
    "Entretenimiento y salidas": "#F472B6",
    "Ropa y compras personales": "#FB923C",
    "Gastos medicos": "#EF4444",
    "Hogar renta y ahorro": "#22D3EE",
    "Inventario y mercadería": "#D4AF37",
    "Sueldos y personal": "#3B82F6",
    "Alquiler del local": "#A78BFA",
    "Servicios del negocio": "#10B981",
    "Transporte y entregas": "#22D3EE",
    "Publicidad y marketing": "#F472B6",
    "Impuestos y permisos": "#EF4444",
    "Equipo y mantenimiento": "#FB923C",
    "Gasto ajeno al negocio": "#94A3B8",
}
COLOR_DEFECTO = "#94A3B8"


def _fecha(texto):
    try:
        return date.fromisoformat(str(texto)[:10])
    except ValueError:
        return None


def _sugerir_categoria(descripcion):
    try:
        from src.ml.clasificador import sugerir_categoria

        return sugerir_categoria(descripcion)
    except Exception:
        return None


def _al_cambiar_descripcion(id_usuario):
    nombres = [c["nombre"] for c in db.listar_categorias(contexto.tipo_cuenta())]
    descripcion = st.session_state.get("gasto_descripcion", "")

    aprendida = db.buscar_clasificacion_aprendida(id_usuario, contexto.tipo_cuenta(), descripcion)
    if aprendida in nombres:
        st.session_state["gasto_categoria"] = aprendida
        st.session_state["gasto_sugerida"] = aprendida
        st.session_state["gasto_aviso_ajeno"] = None
        return

    s = sugerencias.sugerir(descripcion, nombres, contexto.es_negocio(), contexto.tipo_negocio())
    categoria = s["categoria"]

    if categoria is None and not contexto.es_negocio():
        propuesta = _sugerir_categoria(descripcion)
        if propuesta in nombres:
            categoria = propuesta

    if categoria:
        st.session_state["gasto_categoria"] = categoria
        st.session_state["gasto_sugerida"] = categoria
    else:
        st.session_state["gasto_sugerida"] = None
    st.session_state["gasto_aviso_ajeno"] = s["palabra"] if s["ajeno"] else None


def _limpiar_aviso():
    st.session_state["gasto_aviso_ajeno"] = None
    st.session_state["gasto_sugerida"] = None


def _guardar_gasto(id_usuario):
    ids = {c["nombre"]: c["id"] for c in db.listar_categorias(contexto.tipo_cuenta())}
    cat_elegida = st.session_state["gasto_categoria"]
    desc = st.session_state["gasto_descripcion"]
    ok, mensaje = db.registrar_gasto(
        id_usuario,
        st.session_state["gasto_monto"],
        desc,
        ids[cat_elegida],
        st.session_state["gasto_fecha"].isoformat(),
    )
    st.session_state["gasto_resultado"] = (ok, mensaje)
    if ok:
        db.aprender_clasificacion(id_usuario, contexto.tipo_cuenta(), desc, ids[cat_elegida])
        inteligencia.evaluar_alertas(id_usuario)
        st.session_state["gasto_monto"] = 0.0
        st.session_state["gasto_descripcion"] = ""
        st.session_state["gasto_fecha"] = date.today()
        st.session_state["gasto_sugerida"] = None
        st.session_state["gasto_aviso_ajeno"] = None


def _mostrar_resumen(id_usuario):
    gastos = db.listar_gastos(id_usuario)
    hoy = date.today()
    mes_ant = hoy.month - 1 or 12
    anio_ant = hoy.year if hoy.month > 1 else hoy.year - 1

    este_mes = 0.0
    anterior = 0.0
    por_categoria = {}
    for g in gastos:
        f = _fecha(g["fecha"])
        if f is None:
            continue
        if (f.year, f.month) == (hoy.year, hoy.month):
            if not g.get("ajeno_negocio"):
                este_mes += g["monto"]
            por_categoria[g["categoria"]] = por_categoria.get(g["categoria"], 0.0) + g["monto"]
        elif (f.year, f.month) == (anio_ant, mes_ant):
            if not g.get("ajeno_negocio"):
                anterior += g["monto"]

    top = max(por_categoria, key=por_categoria.get) if por_categoria else "Sin gastos"
    delta = None
    if anterior > 0:
        delta = f"{(este_mes - anterior) / anterior * 100:+.0f}% vs mes anterior"

    c1, c2, c3 = st.columns(3)
    with c1:
        with st.container(border=True):
            st.metric(contexto.t("gasto_mes"), f"${este_mes:,.2f}", delta=delta, delta_color="inverse")
    with c2:
        with st.container(border=True):
            st.metric("Mes anterior", f"${anterior:,.2f}")
    with c3:
        with st.container(border=True):
            st.caption(contexto.t("gasto_top"))
            st.markdown(f"**{top}**")


def mostrar_formulario_gasto(id_usuario):
    aviso = st.session_state.pop("gasto_aviso_toast", None)
    if aviso:
        st.toast(aviso)

    _mostrar_resumen(id_usuario)

    # Banner Deshacer eliminación si acaba de borrar un gasto
    ultimo_borrado = st.session_state.get("gasto_deshacer")
    if ultimo_borrado:
        with st.container(border=True):
            u1, u2, u3 = st.columns([3, 1, 0.7])
            u1.write(
                f"Se eliminó **{ultimo_borrado['descripcion']}** (${ultimo_borrado['monto']:,.2f})."
            )
            if u2.button("Deshacer", key="btn_undo_gasto", type="primary", use_container_width=True):
                ok_r, _ = db.registrar_gasto(
                    id_usuario,
                    ultimo_borrado["monto"],
                    ultimo_borrado["descripcion"],
                    ultimo_borrado["id_categoria"],
                    ultimo_borrado["fecha"],
                )
                st.session_state.pop("gasto_deshacer", None)
                if ok_r:
                    st.session_state["gasto_aviso_toast"] = "Gasto restaurado."
                st.rerun()
            if u3.button("Cerrar", key="btn_dismiss_undo", use_container_width=True):
                st.session_state.pop("gasto_deshacer", None)
                st.rerun()

    st.subheader(contexto.t("gasto_form"))
    nombres = [c["nombre"] for c in db.listar_categorias(contexto.tipo_cuenta())]

    st.session_state.setdefault("gasto_monto", 0.0)
    st.session_state.setdefault("gasto_descripcion", "")
    st.session_state.setdefault("gasto_fecha", date.today())
    st.session_state.setdefault("gasto_categoria", nombres[0])
    st.session_state.setdefault("gasto_sugerida", None)
    st.session_state.setdefault("gasto_aviso_ajeno", None)
    if st.session_state["gasto_categoria"] not in nombres:
        st.session_state["gasto_categoria"] = nombres[0]
        st.session_state["gasto_sugerida"] = None

    with st.container(border=True):
        st.text_input(
            contexto.t("gasto_desc"),
            key="gasto_descripcion",
            on_change=_al_cambiar_descripcion,
            args=(id_usuario,),
        )
        sugerida = st.session_state.get("gasto_sugerida")
        if sugerida:
            st.markdown(
                '<span style="background:#D4AF37;color:#0A1A33;padding:.2rem .8rem;'
                'border-radius:999px;font-size:.8rem;font-weight:600;">Sugerida: '
                + html.escape(sugerida)
                + "</span>",
                unsafe_allow_html=True,
            )
        palabra = st.session_state.get("gasto_aviso_ajeno")
        if palabra and contexto.es_negocio():
            st.warning(
                f"«{palabra}» no parece un gasto de tu negocio ({contexto.tipo_negocio()}). "
                "Quedó como gasto ajeno y no se descuenta de tu ganancia. "
                "Si sí es del negocio, cambia el rubro."
            )
        col1, col2 = st.columns(2)
        with col1:
            st.number_input("Monto (USD)", min_value=0.0, step=0.5, format="%.2f", key="gasto_monto")
        with col2:
            st.date_input("Fecha", key="gasto_fecha")
        st.selectbox(contexto.t("gasto_cat"), nombres, key="gasto_categoria", on_change=_limpiar_aviso)
        st.button("Guardar gasto", type="primary", on_click=_guardar_gasto, args=(id_usuario,))

    resultado = st.session_state.pop("gasto_resultado", None)
    if resultado:
        ok, mensaje = resultado
        if ok:
            st.toast(mensaje)
        else:
            st.error(mensaje)


def _tarjeta(g):
    color = COLORES.get(g["categoria"], COLOR_DEFECTO)
    descripcion = html.escape(str(g["descripcion"] or "Sin descripción"))
    categoria = html.escape(str(g["categoria"]))
    fecha = html.escape(str(g["fecha"])[:10])
    monto = f"&#36;{g['monto']:,.2f}"
    etiqueta_ajeno = " · Excluido de ganancia" if g.get("ajeno_negocio") else ""
    return (
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:1rem;'
        'margin-bottom:.4rem;padding:.8rem 1rem;border-radius:14px;'
        'background:rgba(128,128,128,.12);border-left:6px solid ' + color + ';">'
        '<div><div style="font-weight:600;">' + descripcion + "</div>"
        '<div style="font-size:.8rem;opacity:.75;">' + categoria + " · " + fecha + etiqueta_ajeno + "</div></div>"
        '<div style="font-size:1.15rem;font-weight:700;white-space:nowrap;">' + monto + "</div></div>"
    )


def mostrar_lista_gastos(id_usuario):
    st.subheader(contexto.t("gasto_lista"))

    gastos = db.listar_gastos(id_usuario)
    if not gastos:
        with st.container(border=True):
            st.markdown("**Aún no hay gastos**")
            st.write("Registra tu primer gasto arriba y aparecerá aquí.")
        return

    cats = db.listar_categorias(contexto.tipo_cuenta())
    cat_ids = {c["nombre"]: c["id"] for c in cats}
    cat_nombres = [c["nombre"] for c in cats]
    meses = sorted({str(g["fecha"])[:7] for g in gastos if len(str(g["fecha"])) >= 7}, reverse=True)

    f1, f2, f3 = st.columns([2, 1.5, 1.2])
    texto_busqueda = f1.text_input("Buscar por descripción", placeholder="Ej. café, luz...", key="filtro_gasto_txt")
    cat_filtro = f2.selectbox("Filtrar categoría", ["Todas"] + cat_nombres, key="filtro_gasto_cat")
    mes_filtro = f3.selectbox("Filtrar mes", ["Todos"] + meses, key="filtro_gasto_mes")

    filtrados = gastos
    if texto_busqueda.strip():
        q = texto_busqueda.strip().lower()
        filtrados = [g for g in filtrados if q in str(g["descripcion"]).lower()]
    if cat_filtro != "Todas":
        filtrados = [g for g in filtrados if g["categoria"] == cat_filtro]
    if mes_filtro != "Todos":
        filtrados = [g for g in filtrados if str(g["fecha"]).startswith(mes_filtro)]

    total = sum(g["monto"] for g in filtrados)
    st.caption(f"{len(filtrados)} gastos mostrados · Total ${total:,.2f}")

    if not filtrados:
        st.info("No hay gastos que coincidan con ese filtro.")
        return

    with st.container(height=500, border=False):
        for g in filtrados[:60]:
            c_card, c_act = st.columns([5, 1.3])
            with c_card:
                st.markdown(_tarjeta(g), unsafe_allow_html=True)
            with c_act:
                b1, b2 = st.columns(2)
                if b1.button("Editar", key=f"ed_g_{g['id']}", use_container_width=True):
                    st.session_state["gasto_editando_id"] = g["id"]
                if b2.button("Borrar", key=f"del_g_{g['id']}", use_container_width=True):
                    copia = db.obtener_gasto(id_usuario, g["id"])
                    ok_del, msg_del = db.borrar_gasto(id_usuario, g["id"])
                    if ok_del:
                        if copia:
                            st.session_state["gasto_deshacer"] = copia
                        st.session_state["gasto_aviso_toast"] = msg_del
                        st.rerun()

            if st.session_state.get("gasto_editando_id") == g["id"]:
                with st.container(border=True):
                    with st.form(f"form_edit_gasto_{g['id']}", border=False):
                        nueva_desc = st.text_input("Descripción", value=g["descripcion"])
                        ec1, ec2, ec3 = st.columns(3)
                        nuevo_monto = ec1.number_input("Monto (USD)", min_value=0.01, value=float(g["monto"]), step=0.5, format="%.2f")
                        nueva_fecha = ec2.date_input("Fecha", value=_fecha(g["fecha"]) or date.today())
                        idx_cat = cat_nombres.index(g["categoria"]) if g["categoria"] in cat_nombres else 0
                        nueva_cat = ec3.selectbox("Categoría", cat_nombres, index=idx_cat)
                        s1, s2 = st.columns(2)
                        guardar_ed = s1.form_submit_button("Guardar cambios", type="primary")
                        cancelar_ed = s2.form_submit_button("Cancelar")

                    if cancelar_ed:
                        st.session_state.pop("gasto_editando_id", None)
                        st.rerun()
                    if guardar_ed:
                        ok_u, msg_u = db.actualizar_gasto(
                            id_usuario,
                            g["id"],
                            nuevo_monto,
                            nueva_desc,
                            cat_ids[nueva_cat],
                            nueva_fecha.isoformat(),
                        )
                        if ok_u:
                            db.aprender_clasificacion(id_usuario, contexto.tipo_cuenta(), nueva_desc, cat_ids[nueva_cat])
                            st.session_state.pop("gasto_editando_id", None)
                            st.session_state["gasto_aviso_toast"] = msg_u
                            st.rerun()
                        else:
                            st.error(msg_u)