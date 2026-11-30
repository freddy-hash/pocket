import sqlite3
from datetime import date

import pytest

from src.analytics import inteligencia
from src.database import db


@pytest.fixture
def db_temporal(tmp_path, monkeypatch):
    ruta = tmp_path / "pocket_test.db"
    monkeypatch.setattr(db, "RUTA_DB", ruta)

    con_base = sqlite3.connect(ruta)
    con_base.executescript(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            usuario TEXT NOT NULL UNIQUE,
            "contraseña" TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS categorias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS transacciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            monto REAL NOT NULL CHECK (monto > 0),
            descripcion TEXT NOT NULL,
            fecha TEXT NOT NULL,
            id_categoria INTEGER NOT NULL,
            id_usuario INTEGER NOT NULL,
            FOREIGN KEY (id_categoria) REFERENCES categorias(id),
            FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
        );
        """
    )
    con_base.commit()
    con_base.close()

    con = db.conectar()
    con.executemany(
        "INSERT OR IGNORE INTO categorias (nombre, tipo) VALUES (?, 'personal')",
        [
            ("Comida y bebida",),
            ("Transporte",),
            ("Servicios basicos",),
        ],
    )
    con.commit()
    con.close()
    return ruta


def test_registro_login_y_edicion_gasto(db_temporal):
    ok, _ = db.registrar_usuario("Ana Test", "anatest", "Clave123", "personal")
    assert ok

    ok_in, user = db.iniciar_sesion("anatest", "Clave123")
    assert ok_in
    assert set(user.keys()) == {"id", "nombre", "usuario", "tipo_cuenta"}

    cats = db.listar_categorias("personal")
    cat_id = cats[0]["id"]
    ok_g, _ = db.registrar_gasto(user["id"], 12.50, "Almuerzo pupusas", cat_id, date.today().isoformat())
    assert ok_g

    gastos = db.listar_gastos(user["id"])
    assert len(gastos) == 1
    gid = gastos[0]["id"]

    ok_u, _ = db.actualizar_gasto(
        user["id"], gid, 15.00, "Almuerzo ejecutiva", cats[1]["id"], date.today().isoformat()
    )
    assert ok_u
    assert db.obtener_gasto(user["id"], gid)["monto"] == 15.00

    db.aprender_clasificacion(user["id"], "personal", "Almuerzo ejecutiva", cats[1]["id"])
    assert db.buscar_clasificacion_aprendida(user["id"], "personal", "almuerzo ejecutiva") == cats[1]["nombre"]

    ok_d, _ = db.borrar_gasto(user["id"], gid)
    assert ok_d
    assert db.listar_gastos(user["id"]) == []


def test_ingresos_presupuestos_metas_y_alertas(db_temporal):
    db.registrar_usuario("Luis Demo", "luisdemo", "Clave123", "personal")
    _, user = db.iniciar_sesion("luisdemo", "Clave123")
    uid = user["id"]
    cats = db.listar_categorias("personal")

    assert db.registrar_ingreso(uid, 500.0, "Quincena", date.today().isoformat())[0]
    assert db.registrar_gasto(uid, 90.0, "Supermercado", cats[0]["id"], date.today().isoformat())[0]

    res = db.resumen_inicio(uid)
    assert res["ingresos_mes"] == 500.0
    assert res["gastos_mes"] == 90.0
    assert res["balance_mes"] == 410.0

    mes_actual = date.today().strftime("%Y-%m")
    assert db.guardar_presupuesto(uid, cats[0]["id"], 100.0, mes_actual)[0]
    inteligencia.evaluar_alertas(uid)
    alertas = db.listar_alertas(uid)
    assert any(a["tipo"] == "presupuesto" for a in alertas)

    assert db.crear_meta(uid, "Fondo emergencia", 200.0, "2026-12-31")[0]
    meta = db.listar_metas(uid)[0]
    assert db.abonar_meta(uid, meta["id"], 50.0, "Primer abono")[0]
    assert len(db.listar_abonos_meta(uid, meta["id"])) == 1


def test_recurrentes_cuentas_negocio_y_asistente(db_temporal, monkeypatch):
    monkeypatch.setattr(inteligencia, "_clave_gemini", lambda: "")
    db.registrar_usuario("Tienda Test", "tiendatest", "Clave123", "negocio")
    _, user = db.iniciar_sesion("tiendatest", "Clave123")
    uid = user["id"]
    cats = db.listar_categorias("negocio")

    hoy = date.today().isoformat()
    assert db.crear_recurrente(
        uid, "Internet fibra", 35.0, cats[0]["id"], "mensual", hoy, auto_generar=True, tipo_cuenta="negocio"
    )[0]
    generados = inteligencia.procesar_recurrentes_pendientes(uid)
    assert generados == 1
    assert len(db.listar_gastos(uid)) == 1

    assert db.crear_cuenta_cobrar(uid, "Carlos", "Pedido camisas", 60.0, hoy)[0]
    cc_id = db.listar_cuentas_cobrar(uid)[0]["id"]
    assert db.marcar_cuenta_cobrar_pagada(uid, cc_id, registrar_como_venta=True)[0]
    assert len(db.listar_ingresos(uid)) == 1

    resp, fuente = inteligencia.responder_asistente(uid, "¿Cómo va mi mes?", "negocio")
    assert fuente == "local"
    assert "$" in resp

    ok_del, _ = db.eliminar_cuenta_usuario(uid, "Clave123")
    assert ok_del