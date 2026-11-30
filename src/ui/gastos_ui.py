import html
from datetime import date

import streamlit as st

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
    """Pide la sugerencia al modelo de Dixy. Si no existe o falla, devuelve None."""
    try:
        from src.ml.clasificador import sugerir_categoria
        return sugerir_categoria(descripcion)
    except Exception:
        return None


def _al_cambiar_descripcion():
    """Se ejecuta al presionar Enter o salir del campo: propone la categoría."""
    nombres = [c["nombre"] for c in db.listar_categorias(contexto.tipo_cuenta())]
    descripcion = st.session_state.get("gasto_descripcion", "")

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
    """Si la persona cambia la categoría a mano, se quita el aviso."""
    st.session_state["gasto_aviso_ajeno"] = None
    st.session_state["gasto_sugerida"] = None


def _guardar_gasto(id_usuario):
    """Guarda el gasto y limpia el formulario si todo sale bien."""
    ids = {c["nombre"]: c["id"] for c in db.listar_categorias(contexto.tipo_cuenta())}
    ok, mensaje = db.registrar_gasto(
        id_usuario,
        st.session_state["gasto_monto"],
        st.session_state["gasto_descripcion"],
        ids[st.session_state["gasto_categoria"]],
        st.session_state["gasto_fecha"].isoformat(),
    )
    st.session_state["gasto_resultado"] = (ok, mensaje)
    if ok:
        st.session_state["gasto_monto"] = 0.0
        st.session_state["gasto_descripcion"] = ""
        st.session_state["gasto_fecha"] = date.today()
        st.session_state["gasto_sugerida"] = None
        st.session_state["gasto_aviso_ajeno"] = None


def _mostrar_resumen(id_usuario):
    """Tres tarjetas arriba: este mes, mes anterior y categoría donde más gastas."""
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
            este_mes += g["monto"]
            por_categoria[g["categoria"]] = por_categoria.get(g["categoria"], 0.0) + g["monto"]
        elif (f.year, f.month) == (anio_ant, mes_ant):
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
    _mostrar_resumen(id_usuario)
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
        )
        sugerida = st.session_state.get("gasto_sugerida")
        if sugerida:
            st.markdown(
                '<span style="background:#D4AF37;color:#0A1A33;padding:.2rem .8rem;'
                'border-radius:999px;font-size:.8rem;font-weight:600;">Sugerida: '
                + html.escape(sugerida) + "</span>",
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
        st.button("Guardar gasto", on_click=_guardar_gasto, args=(id_usuario,))

    resultado = st.session_state.pop("gasto_resultado", None)
    if resultado:
        ok, mensaje = resultado
        if ok:
            st.toast(mensaje, icon="✅")
        else:
            st.error(mensaje)


def _tarjeta(g):
    color = COLORES.get(g["categoria"], COLOR_DEFECTO)
    descripcion = html.escape(str(g["descripcion"] or "Sin descripción"))
    categoria = html.escape(str(g["categoria"]))
    fecha = html.escape(str(g["fecha"])[:10])
    monto = f"&#36;{g['monto']:,.2f}"
    return (
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:1rem;'
        'margin-bottom:.6rem;padding:.8rem 1rem;border-radius:14px;'
        'background:rgba(128,128,128,.12);border-left:6px solid ' + color + ';">'
        '<div><div style="font-weight:600;">' + descripcion + "</div>"
        '<div style="font-size:.8rem;opacity:.75;">' + categoria + " · " + fecha + "</div></div>"
        '<div style="font-size:1.2rem;font-weight:700;white-space:nowrap;">' + monto + "</div></div>"
    )


def mostrar_lista_gastos(id_usuario):
    st.subheader(contexto.t("gasto_lista"))

    gastos = db.listar_gastos(id_usuario)
    if not gastos:
        with st.container(border=True):
            st.markdown("**Aún no hay gastos**")
            st.write("Registra tu primer gasto arriba y aparecerá aquí.")
        return

    total = sum(g["monto"] for g in gastos)
    st.caption(f"{len(gastos)} gastos · Total ${total:,.2f}")

    ordenados = sorted(gastos, key=lambda g: str(g["fecha"]), reverse=True)
    with st.container(height=480, border=False):
        for g in ordenados:
            st.markdown(_tarjeta(g), unsafe_allow_html=True)