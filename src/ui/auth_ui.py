import streamlit as st

from src.database import db, demo


def _inicializar_sesion():
    if "usuario" not in st.session_state:
        st.session_state["usuario"] = None
    if "auth_tab" not in st.session_state:
        st.session_state["auth_tab"] = "login"


def usuario_actual():
    _inicializar_sesion()
    return st.session_state["usuario"]


def cerrar_sesion():
    st.session_state["usuario"] = None
    for k in ("perfil_negocio", "perfil_uid", "saludo_visto", "recorrido_paso"):
        st.session_state.pop(k, None)


def _fortaleza_contrasena(clave):
    if not clave:
        return 0, "Ingresa una contraseña", "#64748B"
    if len(clave) < 6:
        return 1, "Muy corta (mínimo 6 caracteres)", "#EF4444"
    puntos = 1
    if len(clave) >= 9:
        puntos += 1
    if any(c.isupper() for c in clave) and any(c.islower() for c in clave):
        puntos += 1
    if any(c.isdigit() for c in clave) or any(not c.isalnum() for c in clave):
        puntos += 1
    if puntos <= 2:
        return 2, "Aceptable", "#F59E0B"
    if puntos == 3:
        return 3, "Buena", "#3B82F6"
    return 4, "Fuerte", "#10B981"


def _entrar_como_demo(usuario_demo, clave_demo):
    demo.asegurar_demos(forzar=False)
    ok, resultado = db.iniciar_sesion(usuario_demo, clave_demo)
    if ok:
        st.session_state["usuario"] = resultado
        st.session_state["opcion_menu"] = "inicio"
        st.rerun()
    else:
        st.error(resultado)


def mostrar_autenticacion():
    """Pantalla de acceso de 2 columnas con Demos rápidas, Login y Crear cuenta."""
    _inicializar_sesion()
    demo.asegurar_demos(forzar=False)

    col_izq, col_der = st.columns([1.05, 1], gap="large")

    with col_izq:
        st.markdown(
            """
            <div style="padding: 8px 0 18px 0;">
              <div style="display:flex;align-items:center;gap:12px;">
                <div style="width:44px;height:44px;border-radius:14px;background:#12274A;border:1px solid rgba(212,175,55,0.60);display:flex;align-items:center;justify-content:center;box-shadow:0 8px 20px rgba(0,0,0,0.35);">
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                    <path d="M4 6C4 4.895 4.895 4 6 4H18C19.105 4 20 4.895 20 6V13.5C20 17.5 16.418 20.5 12 20.5C7.582 20.5 4 17.5 4 13.5V6Z" stroke="#D4AF37" stroke-width="2"/>
                    <circle cx="12" cy="12" r="3" fill="#D4AF37"/>
                  </svg>
                </div>
                <div>
                  <div class="notranslate" translate="no" style="font-size:28px;font-weight:700;line-height:1.1;color:#FFFFFF;">Pocket</div>
                  <div style="font-size:12px;color:#E2C974;">Tus finanzas en tu bolsillo</div>
                </div>
              </div>
              <div class="pk-hero-title">
                Claridad bancaria para tus gastos personales y tu pequeño negocio.
              </div>
              <p style="margin-top:12px;font-size:14.5px;color:#CBD5E1;line-height:1.6;">
                Registra movimientos en segundos, controla presupuestos con alertas inteligentes, proyecta tus metas en USD y recibe orientación real sobre tu dinero.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.container(border=True):
            st.markdown("<span class='pk-demo-box-mark'></span>", unsafe_allow_html=True)
            c_tit, c_res = st.columns([1.25, 1])
            c_tit.markdown(
                "<div style='padding-top:6px;color:#D4AF37;font-size:12.5px;font-weight:600;'>Acceso rápido de demostración</div>",
                unsafe_allow_html=True,
            )
            if c_res.button("↻ Restaurar datos demo", key="btn_reset_demo", use_container_width=True):
                demo.asegurar_demos(forzar=True)
                st.toast("Datos de demostración restaurados correctamente.")

            d1, d2 = st.columns(2)
            with d1:
                if st.button(
                    "Demo Personal\ndemo_personal · Pocket2026",
                    key="btn_demo_p",
                    type="secondary",
                    use_container_width=True,
                ):
                    _entrar_como_demo("demo_personal", "Pocket2026")
            with d2:
                if st.button(
                    "Demo Negocio\ndemo_negocio · Tienda2026",
                    key="btn_demo_n",
                    type="secondary",
                    use_container_width=True,
                ):
                    _entrar_como_demo("demo_negocio", "Tienda2026")

    with col_der:
        with st.container(border=True):
            st.markdown("<span class='pk-auth-box-mark'></span>", unsafe_allow_html=True)
            modo = st.session_state["auth_tab"]
            t1, t2 = st.columns(2, gap="small")
            with t1:
                if st.button(
                    "Iniciar sesión",
                    key="tab_login_btn",
                    type="primary" if modo == "login" else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["auth_tab"] = "login"
                    st.rerun()
            with t2:
                if st.button(
                    "Crear cuenta",
                    key="tab_reg_btn",
                    type="primary" if modo == "register" else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["auth_tab"] = "register"
                    st.rerun()

            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

            if modo == "login":
                u_login = st.text_input("Usuario", placeholder="Tu usuario", key="login_user")
                p_login = st.text_input(
                    "Contraseña", type="password", placeholder="••••••••", key="login_pass"
                )
                if st.button("Entrar a Pocket", type="primary", use_container_width=True, key="btn_login"):
                    with st.spinner("Ingresando..."):
                        ok, resultado = db.iniciar_sesion(u_login, p_login)
                    if ok:
                        st.session_state["usuario"] = resultado
                        st.session_state["opcion_menu"] = "inicio"
                        st.rerun()
                    else:
                        st.error(resultado)
            else:
                nombre = st.text_input("Nombre completo", placeholder="Ej. María López", key="reg_name")
                usuario = st.text_input("Usuario", placeholder="Ej. marialopez", key="reg_user")
                contrasena = st.text_input(
                    "Contraseña (mínimo 6 caracteres)",
                    type="password",
                    placeholder="Mínimo 6 caracteres",
                    key="reg_pass",
                )

                puntos, etiqueta, color = _fortaleza_contrasena(contrasena)
                barras_html = "".join(
                    f'<span style="flex:1;height:6px;border-radius:99px;background:{color if i < puntos else "rgba(148,163,184,0.25)"};"></span>'
                    for i in range(4)
                )
                st.markdown(
                    f'<div style="display:flex;gap:6px;margin:4px 0 4px 0;">{barras_html}</div>'
                    f'<div style="font-size:11px;color:#CBD5E1;margin-bottom:8px;">Fortaleza: {etiqueta}</div>',
                    unsafe_allow_html=True,
                )

                tipo = st.radio(
                    "Tipo de cuenta",
                    ["Personal", "Negocio"],
                    horizontal=True,
                    key="reg_tipo",
                )
                texto_btn = (
                    "Continuar a configurar negocio"
                    if tipo == "Negocio"
                    else "Crear cuenta gratis"
                )
                if st.button(texto_btn, type="primary", use_container_width=True, key="btn_reg"):
                    with st.spinner("Creando tu cuenta..."):
                        ok, mensaje = db.registrar_usuario(nombre, usuario, contrasena, tipo.lower())
                        if not ok:
                            st.error(mensaje)
                        else:
                            ok_in, res_in = db.iniciar_sesion(usuario, contrasena)
                            if ok_in:
                                st.session_state["usuario"] = res_in
                                st.session_state["opcion_menu"] = "inicio"
                                st.rerun()
                            else:
                                st.success(mensaje)

    st.markdown("<hr style='border-color:rgba(212,175,55,0.18);margin-top:24px;'>", unsafe_allow_html=True)
    f1, f2 = st.columns([1.4, 1])
    f1.caption("Equipo Ledgerline · UGB El Salvador")
    with f2.expander("Privacidad y términos de uso"):
        st.write(
            "Tus registros se guardan aislados por usuario, con contraseñas cifradas mediante bcrypt. "
            "Puedes exportar o eliminar tus datos en Ajustes. Las recomendaciones tienen fines educativos y no sustituyen asesoría financiera profesional."
        )


def mostrar_barra_usuario():
    """Muestra el resumen del usuario y cerrar sesión al final de la barra lateral."""
    usuario = usuario_actual()
    if usuario:
        st.sidebar.markdown("---")
        st.sidebar.caption(f"Sesión activa: {usuario['nombre']}")
        if st.sidebar.button("Cerrar sesión", use_container_width=True):
            cerrar_sesion()
            st.rerun()