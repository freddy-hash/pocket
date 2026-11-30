import streamlit as st

TEXTOS = {
    "personal": {
        "menu_titulo": "Pocket",
        "menu_gastos": "Gastos",
        "menu_presupuestos": "Presupuestos",
        "menu_metas": "Metas de Ahorro",
        "menu_reportes": "Reportes",
        "gasto_form": "Registrar gasto",
        "gasto_lista": "Mis gastos",
        "gasto_mes": "Gastado este mes",
        "gasto_top": "Donde más gastas",
        "gasto_desc": "Descripción (presiona Enter para sugerir la categoría)",
        "gasto_cat": "Categoría (sugerida automáticamente, puedes cambiarla)",
        "graf_titulo": "Tus gastos en gráficos",
        "pres_titulo": "Presupuestos mensuales",
        "pres_limite": "Límite de gasto ($)",
        "pres_tab1": "Establecer presupuesto",
        "pres_tab2": "Ver presupuestos",
        "meta_titulo": "Metas de ahorro",
        "meta_tab1": "Crear meta",
        "meta_tab2": "Mis metas",
        "meta_nombre": "Nombre de la meta (ej. Fondo de emergencia, Viaje)",
        "meta_inicial": "Ahorro inicial ($)",
        "meta_total": "Total ahorrado",
        "meta_progreso": "Ahorrado",
    },
    "negocio": {
        "menu_titulo": "Pocket Negocio",
        "menu_gastos": "Gastos del negocio",
        "menu_presupuestos": "Presupuesto operativo",
        "menu_metas": "Metas del negocio",
        "menu_reportes": "Reportes",
        "gasto_form": "Registrar gasto del negocio",
        "gasto_lista": "Gastos del negocio",
        "gasto_mes": "Gastos de este mes",
        "gasto_top": "Mayor rubro de gasto",
        "gasto_desc": "Descripción del gasto (presiona Enter para sugerir el rubro)",
        "gasto_cat": "Rubro del gasto (sugerido automáticamente, puedes cambiarlo)",
        "graf_titulo": "Gastos del negocio en gráficos",
        "pres_titulo": "Presupuesto operativo mensual",
        "pres_limite": "Tope de gasto operativo ($)",
        "pres_tab1": "Definir presupuesto operativo",
        "pres_tab2": "Ver presupuesto operativo",
        "meta_titulo": "Metas del negocio",
        "meta_tab1": "Nueva meta",
        "meta_tab2": "Metas del negocio",
        "meta_nombre": "Nombre de la meta (ej. Meta de ventas, Equipo nuevo, Local nuevo)",
        "meta_inicial": "Aporte inicial ($)",
        "meta_total": "Total reunido",
        "meta_progreso": "Reunido",
    },
}


def tipo_cuenta():
    usuario = st.session_state.get("usuario") or {}
    return "negocio" if usuario.get("tipo_cuenta") == "negocio" else "personal"


def es_negocio():
    return tipo_cuenta() == "negocio"


def t(clave):
    return TEXTOS[tipo_cuenta()][clave]


def perfil_negocio():
    """Datos del negocio guardados en la sesión (nombre y tipo)."""
    return st.session_state.get("perfil_negocio") or {}


def tipo_negocio():
    return perfil_negocio().get("tipo_negocio")


def nombre_negocio():
    return perfil_negocio().get("nombre_negocio") or "Tu negocio"


def menu_items():
    """Devuelve la lista (clave, etiqueta, ícono) del menú según el tipo de cuenta."""
    items = [
        ("gastos", t("menu_gastos"), "wallet2"),
        ("presupuestos", t("menu_presupuestos"), "pie-chart"),
        ("metas", t("menu_metas"), "bullseye"),
        ("reportes", t("menu_reportes"), "file-earmark-bar-graph"),
    ]
    if es_negocio():
        items.insert(0, ("negocio", "Negocio", "shop"))
    return items