import io
import json

import pandas as pd
import streamlit as st

from src.database import db, perfil
from src.ui import auth_ui

OPCIONES_TEMA = ["auto", "oscuro", "claro"]
ETIQUETAS_TEMA = {"auto": "Automático", "oscuro": "Oscuro", "claro": "Claro"}


def mostrar_seccion_ajustes(usuario):
    id_usuario = usuario["id"]
    aviso = st.session_state.pop("ajustes_aviso", None)
    if aviso:
        st.toast(aviso)

    st.subheader("Ajustes de cuenta y privacidad")
    prefs = db.obtener_preferencias_usuario(id_usuario)

    tab_perfil, tab_seg, tab_datos = st.tabs(["Perfil y modo", "Seguridad", "Exportar o eliminar cuenta"])

    with tab_perfil:
        with st.container(border=True):
            st.markdown("**Apariencia (cambio inmediato)**")
            tema_actual = st.session_state.get("tema_app") or prefs.get("tema", "oscuro")
            if tema_actual not in OPCIONES_TEMA:
                tema_actual = "oscuro"
            tema_nuevo = st.radio(
                "Tema de la aplicación",
                OPCIONES_TEMA,
                index=OPCIONES_TEMA.index(tema_actual),
                format_func=lambda x: ETIQUETAS_TEMA[x],
                horizontal=True,
                key="ajustes_tema_radio",
            )
            if tema_nuevo != tema_actual:
                db.actualizar_tema_usuario(id_usuario, tema_nuevo)
                st.session_state["tema_app"] = tema_nuevo
                st.session_state["ajustes_aviso"] = f"Tema cambiado a {ETIQUETAS_TEMA[tema_nuevo]}."
                st.rerun()

        with st.container(border=True):
            st.markdown("**Información personal**")
            with st.form("form_ajustes_perfil", border=False):
                nuevo_nombre = st.text_input("Nombre completo", value=usuario["nombre"])
                nuevo_tipo = st.radio(
                    "Tipo de cuenta",
                    ["personal", "negocio"],
                    index=0 if usuario["tipo_cuenta"] == "personal" else 1,
                    format_func=lambda x: "Personal" if x == "personal" else "Negocio",
                    horizontal=True,
                )
                st.text_input(
                    "Moneda predeterminada",
                    value="USD ($) — Dólar estadounidense (El Salvador)",
                    disabled=True,
                )
                guardar_p = st.form_submit_button("Guardar cambios", type="primary")

            if guardar_p:
                ok1, msg1 = db.actualizar_perfil_usuario(id_usuario, nuevo_nombre)
                if not ok1:
                    st.error(msg1)
                else:
                    db.cambiar_tipo_cuenta(id_usuario, nuevo_tipo)
                    st.session_state["usuario"]["nombre"] = nuevo_nombre.strip()
                    st.session_state["usuario"]["tipo_cuenta"] = nuevo_tipo
                    if nuevo_tipo == "negocio":
                        st.session_state["perfil_negocio"] = perfil.obtener_perfil(id_usuario)
                        st.session_state["perfil_uid"] = id_usuario
                    st.session_state["ajustes_aviso"] = "Perfil actualizado correctamente."
                    st.rerun()

    with tab_seg:
        with st.container(border=True):
            st.markdown("**Cambiar contraseña**")
            with st.form("form_cambiar_clave", border=False):
                actual = st.text_input("Contraseña actual", type="password")
                nueva = st.text_input("Nueva contraseña (mínimo 6 caracteres)", type="password")
                confirmar = st.text_input("Confirmar nueva contraseña", type="password")
                guardar_c = st.form_submit_button("Actualizar contraseña", type="primary")

            if guardar_c:
                if nueva != confirmar:
                    st.error("La confirmación no coincide con la nueva contraseña.")
                else:
                    ok_c, msg_c = db.cambiar_contrasena(id_usuario, actual, nueva)
                    if ok_c:
                        st.session_state["ajustes_aviso"] = msg_c
                        st.rerun()
                    else:
                        st.error(msg_c)

    with tab_datos:
        with st.container(border=True):
            st.markdown("**Exportar toda mi información**")
            st.write("Descarga una copia completa de tus gastos, ingresos, presupuestos, metas y pagos.")
            datos = db.exportar_todo_usuario(id_usuario)
            json_bytes = json.dumps(datos, ensure_ascii=False, indent=2).encode("utf-8")

            df_all_g = pd.DataFrame(datos["gastos"])
            csv_buf = io.StringIO()
            df_all_g.to_csv(csv_buf, index=False)
            csv_bytes = csv_buf.getvalue().encode("utf-8-sig")

            e1, e2 = st.columns(2)
            e1.download_button(
                "Descargar respaldo JSON",
                data=json_bytes,
                file_name=f"pocket_respaldo_{usuario['usuario']}.json",
                mime="application/json",
                use_container_width=True,
            )
            e2.download_button(
                "Descargar gastos CSV",
                data=csv_bytes,
                file_name=f"pocket_gastos_{usuario['usuario']}.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with st.container(border=True):
            st.markdown("**Zona de riesgo: eliminar cuenta**")
            st.warning("Esta acción borra permanentemente tu usuario y todos tus registros.")
            with st.form("form_eliminar_cuenta", border=False):
                clave_conf = st.text_input("Escribe tu contraseña para confirmar", type="password")
                btn_del = st.form_submit_button("Eliminar mi cuenta definitivamente")
            if btn_del:
                ok_d, msg_d = db.eliminar_cuenta_usuario(id_usuario, clave_conf)
                if ok_d:
                    auth_ui.cerrar_sesion()
                    st.toast(msg_d)
                    st.rerun()
                else:
                    st.error(msg_d)