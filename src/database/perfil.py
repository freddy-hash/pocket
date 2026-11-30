import sqlite3

from src.database import db

CATEGORIA_AJENA = "Gasto ajeno al negocio"

TIPOS_NEGOCIO = [
    "Tienda de ropa y accesorios",
    "Restaurante, comedor o cafetería",
    "Tienda de abarrotes o minisúper",
    "Venta de frutas y verduras",
    "Belleza y salón",
    "Tecnología y reparaciones",
    "Servicios profesionales",
    "Otro tipo de negocio",
]


def _asegurar(conexion):
    """Crea las columnas del perfil y la categoría de gastos ajenos si no existen."""
    columnas = [f["name"] for f in conexion.execute("PRAGMA table_info(usuarios)").fetchall()]
    if "tipo_negocio" not in columnas:
        conexion.execute("ALTER TABLE usuarios ADD COLUMN tipo_negocio TEXT")
    if "nombre_negocio" not in columnas:
        conexion.execute("ALTER TABLE usuarios ADD COLUMN nombre_negocio TEXT")
    try:
        existe = conexion.execute(
            "SELECT 1 FROM categorias WHERE nombre = ?", (CATEGORIA_AJENA,)
        ).fetchone()
        if existe is None:
            conexion.execute(
                "INSERT INTO categorias (nombre, tipo) VALUES (?, 'negocio')", (CATEGORIA_AJENA,)
            )
    except sqlite3.Error:
        pass
    conexion.commit()


def obtener_perfil(id_usuario):
    """Devuelve {'tipo_negocio': ..., 'nombre_negocio': ...} (None si aún no está configurado)."""
    conexion = db.conectar()
    try:
        _asegurar(conexion)
        fila = conexion.execute(
            "SELECT tipo_negocio, nombre_negocio FROM usuarios WHERE id = ?", (id_usuario,)
        ).fetchone()
        if fila is None:
            return {"tipo_negocio": None, "nombre_negocio": None}
        return {"tipo_negocio": fila["tipo_negocio"], "nombre_negocio": fila["nombre_negocio"]}
    finally:
        conexion.close()


def guardar_perfil(id_usuario, nombre, tipo):
    """Guarda el nombre y el tipo de negocio. Devuelve (True/False, mensaje)."""
    nombre = (nombre or "").strip() or "Mi negocio"
    if tipo not in TIPOS_NEGOCIO:
        return False, "Elige un tipo de negocio de la lista."

    conexion = db.conectar()
    try:
        _asegurar(conexion)
        conexion.execute(
            "UPDATE usuarios SET tipo_negocio = ?, nombre_negocio = ? WHERE id = ?",
            (tipo, nombre, id_usuario),
        )
        conexion.commit()
        return True, "Negocio configurado."
    finally:
        conexion.close()