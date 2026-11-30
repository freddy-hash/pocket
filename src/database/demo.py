from datetime import date, timedelta
from src.database import db, perfil


def _mes_atras(meses_atras):
    """Devuelve AAAA-MM restando N meses al mes actual."""
    hoy = date.today().replace(day=1)
    for _ in range(meses_atras):
        hoy = (hoy - timedelta(days=1)).replace(day=1)
    return hoy.strftime("%Y-%m")


def _fecha_en_mes(mes_iso, dia):
    d = max(1, min(28, int(dia)))
    return f"{mes_iso}-{d:02d}"


def _mapa_categorias(tipo):
    return {c["nombre"]: c["id"] for c in db.listar_categorias(tipo)}


def asegurar_demos(forzar=False):
    """Crea demo_personal y demo_negocio si no existen (o las reinicia si forzar=True)."""
    conexion = db.conectar()
    try:
        existe_p = conexion.execute("SELECT id FROM usuarios WHERE usuario = 'demo_personal'").fetchone()
        existe_n = conexion.execute("SELECT id FROM usuarios WHERE usuario = 'demo_negocio'").fetchone()

        if not forzar and existe_p and existe_n:
            return False

        if forzar:
            for u in ("demo_personal", "demo_negocio"):
                fila = conexion.execute("SELECT id FROM usuarios WHERE usuario = ?", (u,)).fetchone()
                if fila:
                    uid = fila["id"]
                    for tabla in (
                        "abonos_meta", "metas_ahorro", "presupuestos", "pagos_recurrentes",
                        "alertas", "cuentas_por_cobrar", "cuentas_por_pagar",
                        "chat_asistente", "clasificador_aprendizaje", "ingresos", "transacciones"
                    ):
                        conexion.execute(f"DELETE FROM {tabla} WHERE id_usuario = ?", (uid,))
                    conexion.execute("DELETE FROM usuarios WHERE id = ?", (uid,))
            conexion.commit()
    finally:
        conexion.close()

    m0 = _mes_atras(0)
    m1 = _mes_atras(1)
    m2 = _mes_atras(2)

    # 1. Demo Personal
    ok_p, _ = db.registrar_usuario("Carlos Mendoza", "demo_personal", "Pocket2026", "personal")
    if ok_p:
        _, u_p = db.iniciar_sesion("demo_personal", "Pocket2026")
        uid = u_p["id"]
        db.marcar_tour_completado(uid)
        cats = _mapa_categorias("personal")
        primera_cat = next(iter(cats.values()))

        def cat_p(nombre):
            return cats.get(nombre, primera_cat)

        for m in (m2, m1, m0):
            db.registrar_ingreso(uid, 425.00, "Salario quincena 1", _fecha_en_mes(m, 1), "Sueldo", "Transferencia", "", "personal")
            db.registrar_ingreso(uid, 425.00, "Salario quincena 2", _fecha_en_mes(m, 15), "Sueldo", "Transferencia", "", "personal")
        db.registrar_ingreso(uid, 85.00, "Diseño gráfico freelance", _fecha_en_mes(m0, 12), "Extras", "Transferencia", "", "personal")

        movimientos_p = [
            (210.00, "Alquiler apartamento San Miguel", "Hogar renta y ahorro", _fecha_en_mes(m2, 2)),
            (68.50, "Super Selectos despensa", "Comida y bebida", _fecha_en_mes(m2, 5)),
            (32.00, "Recibo luz CAESS", "Servicios basicos", _fecha_en_mes(m2, 9)),
            (95.00, "Cuota universidad UGB", "Educación y materiales", _fecha_en_mes(m2, 18)),
            (210.00, "Alquiler apartamento San Miguel", "Hogar renta y ahorro", _fecha_en_mes(m1, 2)),
            (74.20, "Despensa mercado", "Comida y bebida", _fecha_en_mes(m1, 6)),
            (29.99, "Internet Claro hogar", "Servicios basicos", _fecha_en_mes(m1, 8)),
            (38.00, "Gasolina carro", "Transporte", _fecha_en_mes(m1, 14)),
            (95.00, "Cuota universidad UGB", "Educación y materiales", _fecha_en_mes(m1, 18)),
            (210.00, "Alquiler apartamento San Miguel", "Hogar renta y ahorro", _fecha_en_mes(m0, 2)),
            (84.00, "Super Selectos compra mensual", "Comida y bebida", _fecha_en_mes(m0, 4)),
            (36.50, "Pupusas y almuerzos", "Comida y bebida", _fecha_en_mes(m0, 11)),
            (29.99, "Internet Claro hogar", "Servicios basicos", _fecha_en_mes(m0, 8)),
            (34.50, "Recibo energía AES", "Servicios basicos", _fecha_en_mes(m0, 10)),
            (44.00, "Gasolina y Uber", "Transporte", _fecha_en_mes(m0, 13)),
            (95.00, "Cuota universidad UGB", "Educación y materiales", _fecha_en_mes(m0, 16)),
            (42.00, "Cine Metrocentro y cena", "Entretenimiento y salidas", _fecha_en_mes(m0, 20)),
        ]
        for monto, desc, nombre_cat, f in movimientos_p:
            db.registrar_gasto(uid, monto, desc, cat_p(nombre_cat), f)

        # Presupuestos: verde, amarillo >=80%, rojo >=100%
        db.guardar_presupuesto(uid, cat_p("Comida y bebida"), 140.00, m0)       # ~86% amarillo
        db.guardar_presupuesto(uid, cat_p("Entretenimiento y salidas"), 35.00, m0)  # >100% rojo
        db.guardar_presupuesto(uid, cat_p("Transporte"), 80.00, m0)            # 55% verde

        # Metas de ahorro
        db.crear_meta(uid, "Fondo de emergencia", 500.00, f"{date.today().year}-12-31")
        db.crear_meta(uid, "Laptop programación", 750.00, "2027-03-15")
        metas = db.listar_metas(uid)
        if len(metas) >= 2:
            db.abonar_meta(uid, metas[0]["id"], 425.00, "Ahorro acumulado")
            db.abonar_meta(uid, metas[1]["id"], 225.00, "Primer abono")

        # Pagos recurrentes y alertas
        con = db.conectar()
        try:
            con.execute(
                "INSERT INTO pagos_recurrentes (id_usuario, tipo_cuenta, nombre, monto, id_categoria, frecuencia, dia_cobro, proximo_cobro, auto_generar, activo) "
                "VALUES (?, 'personal', 'Internet Claro hogar', 29.99, ?, 'mensual', 8, ?, 1, 1)",
                (uid, cat_p("Servicios basicos"), _fecha_en_mes(m0, 28)),
            )
            con.execute(
                "INSERT INTO pagos_recurrentes (id_usuario, tipo_cuenta, nombre, monto, id_categoria, frecuencia, dia_cobro, proximo_cobro, auto_generar, activo) "
                "VALUES (?, 'personal', 'Cuota universidad UGB', 95.00, ?, 'mensual', 18, ?, 0, 1)",
                (uid, cat_p("Educación y materiales"), _fecha_en_mes(m0, 27)),
            )
            con.execute(
                "INSERT INTO alertas (id_usuario, tipo, titulo, mensaje, severidad, leida, fecha, referencia_clave) "
                "VALUES (?, 'presupuesto_100', 'Presupuesto superado en Entretenimiento', 'Has superado el límite mensual de $35.00.', 'danger', 0, ?, 'demo_p_1')",
                (uid, date.today().isoformat()),
            )
            con.execute(
                "INSERT INTO alertas (id_usuario, tipo, titulo, mensaje, severidad, leida, fecha, referencia_clave) "
                "VALUES (?, 'presupuesto_80', 'Cerca del límite en Comida y bebida', 'Llevas más del 80% de tu presupuesto mensual.', 'warning', 0, ?, 'demo_p_2')",
                (uid, date.today().isoformat()),
            )
            con.commit()
        finally:
            con.close()

    # 2. Demo Negocio
    ok_n, _ = db.registrar_usuario("Sofía Ramírez", "demo_negocio", "Tienda2026", "negocio")
    if ok_n:
        _, u_n = db.iniciar_sesion("demo_negocio", "Tienda2026")
        uid_n = u_n["id"]
        db.marcar_tour_completado(uid_n)
        perfil.guardar_perfil(uid_n, "Boutique El Dorado", "Tienda de ropa y accesorios")
        cats_n = _mapa_categorias("negocio")
        primera_n = next(iter(cats_n.values()))

        def cat_n(nombre):
            return cats_n.get(nombre, primera_n)

        db.registrar_ingreso(uid_n, 680.00, "Venta lote camisas casuales", _fecha_en_mes(m2, 10), "Venta de productos", "Efectivo", "Clientes tienda", "negocio")
        db.registrar_ingreso(uid_n, 890.00, "Venta vestidos temporada", _fecha_en_mes(m2, 22), "Venta de productos", "Tarjeta", "Clientes tienda", "negocio")
        db.registrar_ingreso(uid_n, 940.00, "Venta jeans y blusas", _fecha_en_mes(m1, 14), "Venta de productos", "Transferencia", "Clientes tienda", "negocio")
        db.registrar_ingreso(uid_n, 720.00, "Venta vestidos graduación", _fecha_en_mes(m0, 9), "Venta de productos", "Tarjeta", "Valeria Cruz", "negocio")
        db.registrar_ingreso(uid_n, 595.00, "Combo blusas y carteras", _fecha_en_mes(m0, 18), "Venta de productos", "Efectivo", "Ana Morales", "negocio")

        for m in (m2, m1, m0):
            db.registrar_gasto(uid_n, 280.00, "Alquiler local centro", cat_n("Alquiler del local"), _fecha_en_mes(m, 2))
            db.registrar_gasto(uid_n, 240.00, "Planilla vendedora", cat_n("Sueldos y personal"), _fecha_en_mes(m, 15))
        db.registrar_gasto(uid_n, 520.00, "Compra lote mercadería", cat_n("Inventario y mercadería"), _fecha_en_mes(m0, 5))
        db.registrar_gasto(uid_n, 24.50, "Verduras y tomates supermercado", cat_n("Gasto ajeno al negocio"), _fecha_en_mes(m0, 19))

        db.crear_meta(uid_n, "Segunda vitrina y punto de venta", 900.00, "2027-02-15")
        metas_n = db.listar_metas(uid_n)
        if metas_n:
            db.abonar_meta(uid_n, metas_n[0]["id"], 540.00, "Ahorro de ventas")

    return True


if __name__ == "__main__":
    asegurar_demos(forzar=True)
    print("Cuentas demo cargadas: demo_personal / Pocket2026 y demo_negocio / Tienda2026")