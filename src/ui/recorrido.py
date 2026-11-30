import streamlit as st

from src.database import db

_PASOS_PERSONAL = [
    (
        "Paso 1 de 3",
        "¿Qué es Pocket?",
        "Tu centro de control financiero para El Salvador. Lleva tus ingresos, gastos, presupuestos y metas en dólares USD con la claridad de una app bancaria.",
    ),
    (
        "Paso 2 de 3",
        "Registra un gasto en segundos",
        "Escribe qué compraste (por ejemplo 'pupusas' o 'recibo luz') y Pocket sugiere automáticamente la categoría correcta.",
    ),
    (
        "Paso 3 de 3",
        "Controla límites y metas",
        "Configura presupuestos con alertas al 80% y 100%, programa pagos recurrentes y sigue cuánto te falta para lograr tus metas de ahorro.",
    ),
]

_PASOS_NEGOCIO = [
    (
        "Paso 1 de 3",
        "¿Qué es Pocket Negocio?",
        "Tu panel financiero para controlar ventas, gastos operativos, ganancia neta, cuentas por cobrar ('fiado') y cuentas por pagar en dólares USD.",
    ),
    (
        "Paso 2 de 3",
        "Separa lo personal del negocio",
        "Si registras por error un gasto que no corresponde al giro de tu empresa, Pocket lo marca como 'Gasto ajeno al negocio' para no alterar tu ganancia.",
    ),
    (
        "Paso 3 de 3",
        "Presupuesto operativo y metas",
        "Controla tus límites mensuales, visualiza tus productos más vendidos y descarga reportes en PDF o Excel en un clic.",
    ),
]


def mostrar_recorrido_si_aplica(usuario):
    """Muestra el recorrido de 3 tarjetas si la cuenta es nueva. Devuelve True si está activo."""
    prefs = db.obtener_preferencias_usuario(usuario["id"])
    if prefs.get("tour_completado", 1) == 1:
        return False

    pasos = _PASOS_NEGOCIO if usuario.get("tipo_cuenta") == "negocio" else _PASOS_PERSONAL
    paso = int(st.session_state.get("recorrido_paso", 0))
    paso = max(0, min(len(pasos) - 1, paso))
    etiqueta, titulo, descripcion = pasos[paso]

    _, col_c, _ = st.columns([0.15, 1, 0.15])
    with col_c:
        with st.container(border=True):
            c1, c2 = st.columns([1.4, 1])
            c1.markdown(
                f"<span style='color:#D4AF37;font-size:12px;font-weight:600;'>{etiqueta}</span>",
                unsafe_allow_html=True,
            )
            if c2.button("Saltar recorrido", key="btn_saltar_tour", use_container_width=True):
                db.marcar_tour_completado(usuario["id"])
                st.session_state.pop("recorrido_paso", None)
                st.rerun()

            st.subheader(titulo)
            st.write(descripcion)

            b1, b2 = st.columns([1, 1])
            with b1:
                puntos = "".join(
                    f'<span style="display:inline-block;height:6px;width:{24 if i == paso else 8}px;'
                    f'border-radius:99px;margin-right:4px;background:{"#D4AF37" if i == paso else "#475569"};"></span>'
                    for i in range(len(pasos))
                )
                st.markdown(f"<div style='padding-top:14px;'>{puntos}</div>", unsafe_allow_html=True)

            with b2:
                texto_sig = "Empezar a usar Pocket" if paso == len(pasos) - 1 else "Siguiente"
                if st.button(texto_sig, type="primary", key="btn_sig_tour", use_container_width=True):
                    if paso < len(pasos) - 1:
                        st.session_state["recorrido_paso"] = paso + 1
                    else:
                        db.marcar_tour_completado(usuario["id"])
                        st.session_state.pop("recorrido_paso", None)
                    st.rerun()
    return True