import sqlite3
import bcrypt
import math
from datetime import date, datetime, timedelta
from pathlib import Path

# Ruta a la base de datos: pocket/data/pocket.db
RUTA_DB = Path(__file__).resolve().parent.parent.parent / "data" / "pocket.db"

# Tablas nuevas de la Entrega 2 (se crean solas si no existen)
SQL_TABLAS_NUEVAS = """
CREATE TABLE IF NOT EXISTS presupuestos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL,
    id_categoria INTEGER NOT NULL,
    limite REAL NOT NULL CHECK (limite > 0),
    mes TEXT NOT NULL,
    UNIQUE (id_usuario, id_categoria, mes),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id),
    FOREIGN KEY (id_categoria) REFERENCES categorias(id)
);

CREATE TABLE IF NOT EXISTS metas_ahorro (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL,
    nombre TEXT NOT NULL,
    monto_objetivo REAL NOT NULL CHECK (monto_objetivo > 0),
    monto_ahorrado REAL NOT NULL DEFAULT 0 CHECK (monto_ahorrado >= 0),
    fecha_creacion TEXT NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
);
"""

# Modo negocio: ventas o ingresos
SQL_INGRESOS = """
CREATE TABLE IF NOT EXISTS ingresos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL,
    monto REAL NOT NULL CHECK (monto > 0),
    descripcion TEXT NOT NULL,
    fecha TEXT NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
);
"""

# Tablas nuevas para la Feria (Fase 1 y Fase 2)
SQL_TABLAS_FERIA = """
CREATE TABLE IF NOT EXISTS abonos_meta (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL,
    id_meta INTEGER NOT NULL,
    monto REAL NOT NULL CHECK (monto > 0),
    nota TEXT DEFAULT '',
    fecha TEXT NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id),
    FOREIGN KEY (id_meta) REFERENCES metas_ahorro(id)
);

CREATE TABLE IF NOT EXISTS pagos_recurrentes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL,
    tipo_cuenta TEXT NOT NULL DEFAULT 'personal',
    nombre TEXT NOT NULL,
    monto REAL NOT NULL CHECK (monto > 0),
    id_categoria INTEGER NOT NULL,
    frecuencia TEXT NOT NULL DEFAULT 'mensual',
    dia_cobro INTEGER NOT NULL DEFAULT 1,
    proximo_cobro TEXT NOT NULL,
    auto_generar INTEGER NOT NULL DEFAULT 0,
    activo INTEGER NOT NULL DEFAULT 1,
    ultimo_generado TEXT DEFAULT '',
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id),
    FOREIGN KEY (id_categoria) REFERENCES categorias(id)
);

CREATE TABLE IF NOT EXISTS alertas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL,
    tipo TEXT NOT NULL,
    titulo TEXT NOT NULL,
    mensaje TEXT NOT NULL,
    severidad TEXT NOT NULL DEFAULT 'info',
    leida INTEGER NOT NULL DEFAULT 0,
    fecha TEXT NOT NULL,
    referencia_clave TEXT DEFAULT '',
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
);

CREATE TABLE IF NOT EXISTS cuentas_por_cobrar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL,
    cliente TEXT NOT NULL,
    concepto TEXT NOT NULL,
    monto REAL NOT NULL CHECK (monto > 0),
    fecha_vencimiento TEXT NOT NULL,
    pagada INTEGER NOT NULL DEFAULT 0,
    fecha_pago TEXT DEFAULT '',
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
);

CREATE TABLE IF NOT EXISTS cuentas_por_pagar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL,
    proveedor TEXT NOT NULL,
    concepto TEXT NOT NULL,
    monto REAL NOT NULL CHECK (monto > 0),
    fecha_vencimiento TEXT NOT NULL,
    pagada INTEGER NOT NULL DEFAULT 0,
    fecha_pago TEXT DEFAULT '',
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
);

CREATE TABLE IF NOT EXISTS chat_asistente (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL,
    rol TEXT NOT NULL,
    mensaje TEXT NOT NULL,
    fuente TEXT NOT NULL DEFAULT 'local',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
);

CREATE TABLE IF NOT EXISTS clasificador_aprendizaje (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL,
    tipo_cuenta TEXT NOT NULL DEFAULT 'personal',
    texto_normalizado TEXT NOT NULL,
    id_categoria INTEGER NOT NULL,
    peso INTEGER NOT NULL DEFAULT 1,
    UNIQUE (id_usuario, tipo_cuenta, texto_normalizado),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id),
    FOREIGN KEY (id_categoria) REFERENCES categorias(id)
);
"""

# Categorías propias del modo negocio
CATEGORIAS_NEGOCIO = [
    "Inventario y mercadería",
    "Sueldos y personal",
    "Alquiler del local",
    "Servicios del negocio",
    "Transporte y entregas",
    "Publicidad y marketing",
    "Impuestos y permisos",
    "Equipo y mantenimiento",
]


def _agregar_columna_si_falta(conexion, tabla, columna, definicion):
    """Agrega una columna de forma segura sin perder datos existentes."""
    try:
        columnas = [f["name"] for f in conexion.execute(f"PRAGMA table_info({tabla})").fetchall()]
        if columnas and columna not in columnas:
            conexion.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {definicion}")
    except sqlite3.Error:
        pass


def _asegurar_columna_tipo(conexion):
    """Agrega la columna tipo_cuenta a usuarios si todavía no existe."""
    columnas = [f["name"] for f in conexion.execute("PRAGMA table_info(usuarios)").fetchall()]
    if "tipo_cuenta" not in columnas:
        conexion.execute(
            "ALTER TABLE usuarios ADD COLUMN tipo_cuenta TEXT NOT NULL DEFAULT 'personal'"
        )
        conexion.commit()


def _asegurar_columnas_feria(conexion):
    """Migraciones idempotentes de columnas nuevas e índices por usuario y fecha."""
    _agregar_columna_si_falta(conexion, "usuarios", "tema", "TEXT NOT NULL DEFAULT 'oscuro'")
    _agregar_columna_si_falta(conexion, "usuarios", "moneda", "TEXT NOT NULL DEFAULT 'USD'")
    _agregar_columna_si_falta(conexion, "usuarios", "tour_completado", "INTEGER NOT NULL DEFAULT 0")
    _agregar_columna_si_falta(conexion, "usuarios", "alerta_80", "INTEGER NOT NULL DEFAULT 1")
    _agregar_columna_si_falta(conexion, "usuarios", "alerta_100", "INTEGER NOT NULL DEFAULT 1")
    _agregar_columna_si_falta(conexion, "usuarios", "alerta_recurrentes", "INTEGER NOT NULL DEFAULT 1")
    _agregar_columna_si_falta(conexion, "usuarios", "alerta_metas", "INTEGER NOT NULL DEFAULT 1")
    _agregar_columna_si_falta(conexion, "usuarios", "alerta_inusual", "INTEGER NOT NULL DEFAULT 1")
    _agregar_columna_si_falta(conexion, "usuarios", "hora_recordatorio", "TEXT NOT NULL DEFAULT '08:30'")

    _agregar_columna_si_falta(conexion, "ingresos", "categoria", "TEXT NOT NULL DEFAULT 'General'")
    _agregar_columna_si_falta(conexion, "ingresos", "metodo_pago", "TEXT NOT NULL DEFAULT 'Efectivo'")
    _agregar_columna_si_falta(conexion, "ingresos", "cliente", "TEXT DEFAULT ''")
    _agregar_columna_si_falta(conexion, "ingresos", "tipo_cuenta", "TEXT NOT NULL DEFAULT 'personal'")

    _agregar_columna_si_falta(conexion, "metas_ahorro", "fecha_limite", "TEXT DEFAULT ''")
    _agregar_columna_si_falta(conexion, "transacciones", "ajeno_negocio", "INTEGER NOT NULL DEFAULT 0")

    try:
        conexion.executescript(
            """
            CREATE INDEX IF NOT EXISTS idx_trans_user_fecha ON transacciones(id_usuario, fecha);
            CREATE INDEX IF NOT EXISTS idx_ingresos_user_fecha ON ingresos(id_usuario, fecha);
            CREATE INDEX IF NOT EXISTS idx_pres_user_mes ON presupuestos(id_usuario, mes);
            CREATE INDEX IF NOT EXISTS idx_alertas_user ON alertas(id_usuario, leida);
            """
        )
    except sqlite3.Error:
        pass
    conexion.commit()


def _asegurar_categorias_negocio(conexion):
    """Marca las categorías actuales como personales y agrega las del negocio."""
    try:
        columnas = [f["name"] for f in conexion.execute("PRAGMA table_info(categorias)").fetchall()]
        if "tipo" not in columnas:
            conexion.execute(
                "ALTER TABLE categorias ADD COLUMN tipo TEXT NOT NULL DEFAULT 'personal'"
            )
        existentes = {f["nombre"] for f in conexion.execute("SELECT nombre FROM categorias").fetchall()}
        for nombre in CATEGORIAS_NEGOCIO:
            if nombre not in existentes:
                conexion.execute(
                    "INSERT INTO categorias (nombre, tipo) VALUES (?, 'negocio')", (nombre,)
                )
        conexion.commit()
    except sqlite3.Error:
        conexion.rollback()


def conectar():
    """Abre la conexión a pocket.db y la devuelve."""
    conexion = sqlite3.connect(RUTA_DB)
    conexion.row_factory = sqlite3.Row
    conexion.executescript(SQL_TABLAS_NUEVAS)
    conexion.executescript(SQL_INGRESOS)
    conexion.executescript(SQL_TABLAS_FERIA)
    _asegurar_columna_tipo(conexion)
    _asegurar_categorias_negocio(conexion)
    _asegurar_columnas_feria(conexion)
    return conexion


def registrar_usuario(nombre, usuario, contrasena, tipo_cuenta="personal"):
    """Registra un usuario nuevo. Devuelve (True/False, mensaje)."""
    nombre = nombre.strip()
    usuario = usuario.strip()

    if not nombre or not usuario or not contrasena:
        return False, "Todos los campos son obligatorios."
    if len(contrasena) < 6:
        return False, "La contraseña debe tener al menos 6 caracteres."
    if len(contrasena.encode("utf-8")) > 72:
        return False, "La contraseña es demasiado larga."

    hash_contrasena = bcrypt.hashpw(
        contrasena.encode("utf-8"), bcrypt.gensalt()
    ).decode("utf-8")

    conexion = conectar()
    try:
        conexion.execute(
            'INSERT INTO usuarios (nombre, usuario, "contraseña", tipo_cuenta) VALUES (?, ?, ?, ?)',
            (nombre, usuario, hash_contrasena, "negocio" if tipo_cuenta == "negocio" else "personal"),
        )
        conexion.commit()
        return True, "Usuario registrado correctamente."
    except sqlite3.IntegrityError:
        return False, "Ese usuario ya existe."
    finally:
        conexion.close()


def iniciar_sesion(usuario, contrasena):
    """Verifica usuario y contraseña. Devuelve (True, datos) o (False, mensaje)."""
    usuario = usuario.strip()

    if not usuario or not contrasena:
        return False, "Escribe tu usuario y contraseña."
    if len(contrasena.encode("utf-8")) > 72:
        return False, "Usuario o contraseña incorrectos."

    conexion = conectar()
    try:
        fila = conexion.execute(
            'SELECT id, nombre, usuario, tipo_cuenta, "contraseña" AS hash FROM usuarios WHERE usuario = ?',
            (usuario,),
        ).fetchone()
    finally:
        conexion.close()

    if fila is None:
        return False, "Usuario o contraseña incorrectos."

    if bcrypt.checkpw(contrasena.encode("utf-8"), fila["hash"].encode("utf-8")):
        return True, {
            "id": fila["id"],
            "nombre": fila["nombre"],
            "usuario": fila["usuario"],
            "tipo_cuenta": fila["tipo_cuenta"],
        }

    return False, "Usuario o contraseña incorrectos."


def obtener_preferencias_usuario(id_usuario):
    """Lee preferencias visuales, tour y alertas del usuario."""
    conexion = conectar()
    try:
        fila = conexion.execute(
            "SELECT tema, moneda, tour_completado, alerta_80, alerta_100, "
            "alerta_recurrentes, alerta_metas, alerta_inusual, hora_recordatorio "
            "FROM usuarios WHERE id = ?",
            (id_usuario,),
        ).fetchone()
        if fila is None:
            return {
                "tema": "oscuro",
                "moneda": "USD",
                "tour_completado": 1,
                "alerta_80": 1,
                "alerta_100": 1,
                "alerta_recurrentes": 1,
                "alerta_metas": 1,
                "alerta_inusual": 1,
                "hora_recordatorio": "08:30",
            }
        return dict(fila)
    finally:
        conexion.close()


def marcar_tour_completado(id_usuario):
    """Guarda que el usuario ya vio o saltó el recorrido inicial."""
    conexion = conectar()
    try:
        conexion.execute("UPDATE usuarios SET tour_completado = 1 WHERE id = ?", (id_usuario,))
        conexion.commit()
    finally:
        conexion.close()


def registrar_gasto(id_usuario, monto, descripcion, id_categoria, fecha=None):
    """Registra un gasto. Devuelve (True/False, mensaje). Fecha en formato AAAA-MM-DD."""
    descripcion = (descripcion or "").strip()

    try:
        monto = float(monto)
    except (TypeError, ValueError):
        return False, "El monto debe ser un número."
    if not math.isfinite(monto):
        return False, "El monto debe ser un número válido."
    monto = round(monto, 2)
    if monto <= 0:
        return False, "El monto debe ser mayor que cero."

    if not descripcion:
        return False, "La descripción no puede estar vacía."

    if fecha is None:
        fecha = date.today().isoformat()
    else:
        try:
            fecha = datetime.strptime(str(fecha), "%Y-%m-%d").date().isoformat()
        except ValueError:
            return False, "La fecha debe tener el formato AAAA-MM-DD."

    conexion = conectar()
    try:
        if conexion.execute("SELECT 1 FROM usuarios WHERE id = ?", (id_usuario,)).fetchone() is None:
            return False, "El usuario no existe."
        cat = conexion.execute("SELECT nombre FROM categorias WHERE id = ?", (id_categoria,)).fetchone()
        if cat is None:
            return False, "La categoría no existe."

        ajeno = 1 if cat["nombre"] == "Gasto ajeno al negocio" else 0
        conexion.execute(
            "INSERT INTO transacciones (monto, descripcion, fecha, id_categoria, id_usuario, ajeno_negocio) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (monto, descripcion, fecha, id_categoria, id_usuario, ajeno),
        )
        conexion.commit()
        return True, "Gasto registrado correctamente."
    finally:
        conexion.close()


def listar_gastos(id_usuario):
    """Devuelve los gastos de un usuario (más recientes primero) como lista de diccionarios."""
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT t.id, t.fecha, t.monto, t.descripcion, c.nombre AS categoria, "
            "COALESCE(t.ajeno_negocio, 0) AS ajeno_negocio "
            "FROM transacciones t "
            "JOIN categorias c ON c.id = t.id_categoria "
            "WHERE t.id_usuario = ? "
            "ORDER BY t.fecha DESC, t.id DESC",
            (id_usuario,),
        ).fetchall()
        return [dict(fila) for fila in filas]
    finally:
        conexion.close()


def listar_categorias(tipo="personal"):
    """Devuelve las categorías (id, nombre) del tipo pedido: 'personal' o 'negocio'."""
    conexion = conectar()
    try:
        try:
            filas = conexion.execute(
                "SELECT id, nombre FROM categorias WHERE tipo = ? ORDER BY id", (tipo,)
            ).fetchall()
        except sqlite3.Error:
            filas = []
        if not filas:
            filas = conexion.execute("SELECT id, nombre FROM categorias ORDER BY id").fetchall()
        return [dict(fila) for fila in filas]
    finally:
        conexion.close()


def _numero_positivo(valor):
    """Convierte a número con 2 decimales. Devuelve None si no es válido o no es mayor que cero."""
    try:
        valor = float(valor)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(valor):
        return None
    valor = round(valor, 2)
    return valor if valor > 0 else None


def _mes_valido(mes):
    """Devuelve el mes en formato AAAA-MM (el actual si es None) o None si es inválido."""
    if mes is None:
        return date.today().strftime("%Y-%m")
    try:
        return datetime.strptime(str(mes), "%Y-%m").strftime("%Y-%m")
    except ValueError:
        return None


# ---------- Presupuestos ----------

def guardar_presupuesto(id_usuario, id_categoria, limite, mes=None):
    """Crea o actualiza el límite mensual de una categoría. Devuelve (True/False, mensaje)."""
    limite = _numero_positivo(limite)
    if limite is None:
        return False, "El límite debe ser un número mayor que cero."

    mes = _mes_valido(mes)
    if mes is None:
        return False, "El mes debe tener el formato AAAA-MM."

    conexion = conectar()
    try:
        if conexion.execute("SELECT 1 FROM usuarios WHERE id = ?", (id_usuario,)).fetchone() is None:
            return False, "El usuario no existe."
        if conexion.execute("SELECT 1 FROM categorias WHERE id = ?", (id_categoria,)).fetchone() is None:
            return False, "La categoría no existe."

        conexion.execute(
            "INSERT INTO presupuestos (id_usuario, id_categoria, limite, mes) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(id_usuario, id_categoria, mes) DO UPDATE SET limite = excluded.limite",
            (id_usuario, id_categoria, limite, mes),
        )
        conexion.commit()
        return True, "Presupuesto guardado correctamente."
    finally:
        conexion.close()


def listar_presupuestos(id_usuario, mes=None):
    """Devuelve los presupuestos de un usuario en un mes (AAAA-MM, por defecto el actual)."""
    mes = _mes_valido(mes)
    if mes is None:
        return []

    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT p.id, p.id_categoria, c.nombre AS categoria, p.limite, p.mes "
            "FROM presupuestos p "
            "JOIN categorias c ON c.id = p.id_categoria "
            "WHERE p.id_usuario = ? AND p.mes = ? "
            "ORDER BY c.id",
            (id_usuario, mes),
        ).fetchall()
        return [dict(fila) for fila in filas]
    finally:
        conexion.close()


def borrar_presupuesto(id_usuario, id_presupuesto):
    """Borra un presupuesto del usuario. Devuelve (True/False, mensaje)."""
    conexion = conectar()
    try:
        cursor = conexion.execute(
            "DELETE FROM presupuestos WHERE id = ? AND id_usuario = ?",
            (id_presupuesto, id_usuario),
        )
        conexion.commit()
        if cursor.rowcount == 0:
            return False, "El presupuesto no existe."
        return True, "Presupuesto eliminado."
    finally:
        conexion.close()


# ---------- Metas de ahorro ----------

def crear_meta(id_usuario, nombre, monto_objetivo, fecha_limite=""):
    """Crea una meta de ahorro. Devuelve (True/False, mensaje)."""
    nombre = (nombre or "").strip()
    if not nombre:
        return False, "La meta necesita un nombre."

    monto_objetivo = _numero_positivo(monto_objetivo)
    if monto_objetivo is None:
        return False, "El monto objetivo debe ser un número mayor que cero."

    conexion = conectar()
    try:
        if conexion.execute("SELECT 1 FROM usuarios WHERE id = ?", (id_usuario,)).fetchone() is None:
            return False, "El usuario no existe."

        conexion.execute(
            "INSERT INTO metas_ahorro (id_usuario, nombre, monto_objetivo, fecha_creacion, fecha_limite) "
            "VALUES (?, ?, ?, ?, ?)",
            (id_usuario, nombre, monto_objetivo, date.today().isoformat(), (fecha_limite or "").strip()),
        )
        conexion.commit()
        return True, "Meta creada correctamente."
    finally:
        conexion.close()


def listar_metas(id_usuario):
    """Devuelve las metas de ahorro de un usuario como lista de diccionarios."""
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT id, nombre, monto_objetivo, monto_ahorrado, fecha_creacion, "
            "COALESCE(fecha_limite, '') AS fecha_limite "
            "FROM metas_ahorro WHERE id_usuario = ? ORDER BY id",
            (id_usuario,),
        ).fetchall()
        return [dict(fila) for fila in filas]
    finally:
        conexion.close()


def abonar_meta(id_usuario, id_meta, monto, nota="Abono a meta"):
    """Suma un abono a una meta del usuario. Devuelve (True/False, mensaje)."""
    monto = _numero_positivo(monto)
    if monto is None:
        return False, "El abono debe ser un número mayor que cero."

    conexion = conectar()
    try:
        cursor = conexion.execute(
            "UPDATE metas_ahorro SET monto_ahorrado = ROUND(monto_ahorrado + ?, 2) "
            "WHERE id = ? AND id_usuario = ?",
            (monto, id_meta, id_usuario),
        )
        if cursor.rowcount == 0:
            conexion.commit()
            return False, "La meta no existe."

        conexion.execute(
            "INSERT INTO abonos_meta (id_usuario, id_meta, monto, nota, fecha) VALUES (?, ?, ?, ?, ?)",
            (id_usuario, id_meta, monto, (nota or "Abono a meta").strip(), date.today().isoformat()),
        )
        conexion.commit()
        return True, "Abono registrado correctamente."
    finally:
        conexion.close()


def borrar_meta(id_usuario, id_meta):
    """Borra una meta del usuario. Devuelve (True/False, mensaje)."""
    conexion = conectar()
    try:
        conexion.execute("DELETE FROM abonos_meta WHERE id_meta = ? AND id_usuario = ?", (id_meta, id_usuario))
        cursor = conexion.execute(
            "DELETE FROM metas_ahorro WHERE id = ? AND id_usuario = ?",
            (id_meta, id_usuario),
        )
        conexion.commit()
        if cursor.rowcount == 0:
            return False, "La meta no existe."
        return True, "Meta eliminada."
    finally:
        conexion.close()


# ---------- Ingresos y ventas ----------

def registrar_ingreso(
    id_usuario,
    monto,
    descripcion,
    fecha=None,
    categoria="General",
    metodo_pago="Efectivo",
    cliente="",
    tipo_cuenta="personal",
):
    """Registra una venta o ingreso. Devuelve (True/False, mensaje)."""
    descripcion = (descripcion or "").strip()
    monto = _numero_positivo(monto)
    if monto is None:
        return False, "El monto debe ser un número mayor que cero."
    if not descripcion:
        return False, "La descripción no puede estar vacía."

    if fecha is None:
        fecha = date.today().isoformat()
    else:
        try:
            fecha = datetime.strptime(str(fecha), "%Y-%m-%d").date().isoformat()
        except ValueError:
            return False, "La fecha debe tener el formato AAAA-MM-DD."

    conexion = conectar()
    try:
        if conexion.execute("SELECT 1 FROM usuarios WHERE id = ?", (id_usuario,)).fetchone() is None:
            return False, "El usuario no existe."
        conexion.execute(
            "INSERT INTO ingresos (id_usuario, monto, descripcion, fecha, categoria, metodo_pago, cliente, tipo_cuenta) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                id_usuario,
                monto,
                descripcion,
                fecha,
                (categoria or "General").strip(),
                (metodo_pago or "Efectivo").strip(),
                (cliente or "").strip(),
                "negocio" if tipo_cuenta == "negocio" else "personal",
            ),
        )
        conexion.commit()
        return True, "Venta registrada correctamente."
    finally:
        conexion.close()


def listar_ingresos(id_usuario):
    """Devuelve las ventas o ingresos de un usuario (más recientes primero)."""
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT id, fecha, monto, descripcion, "
            "COALESCE(categoria, 'General') AS categoria, "
            "COALESCE(metodo_pago, 'Efectivo') AS metodo_pago, "
            "COALESCE(cliente, '') AS cliente "
            "FROM ingresos "
            "WHERE id_usuario = ? ORDER BY fecha DESC, id DESC",
            (id_usuario,),
        ).fetchall()
        return [dict(fila) for fila in filas]
    finally:
        conexion.close()


def borrar_ingreso(id_usuario, id_ingreso):
    """Borra un ingreso o venta del usuario. Devuelve (True/False, mensaje)."""
    conexion = conectar()
    try:
        cursor = conexion.execute(
            "DELETE FROM ingresos WHERE id = ? AND id_usuario = ?",
            (id_ingreso, id_usuario),
        )
        conexion.commit()
        if cursor.rowcount == 0:
            return False, "La venta no existe."
        return True, "Venta eliminada."
    finally:
        conexion.close()


# ---------- Resumen mensual, recurrentes y alertas para Inicio ----------

def listar_recurrentes(id_usuario, solo_activos=False):
    """Devuelve los pagos recurrentes del usuario."""
    conexion = conectar()
    try:
        filtro = "AND r.activo = 1" if solo_activos else ""
        filas = conexion.execute(
            f"SELECT r.*, c.nombre AS categoria "
            f"FROM pagos_recurrentes r "
            f"JOIN categorias c ON c.id = r.id_categoria "
            f"WHERE r.id_usuario = ? {filtro} "
            f"ORDER BY r.activo DESC, r.proximo_cobro ASC",
            (id_usuario,),
        ).fetchall()
        return [dict(fila) for fila in filas]
    finally:
        conexion.close()


def contar_alertas_no_leidas(id_usuario):
    """Cuenta cuántas alertas sin leer tiene el usuario."""
    conexion = conectar()
    try:
        fila = conexion.execute(
            "SELECT COUNT(*) AS total FROM alertas WHERE id_usuario = ? AND leida = 0",
            (id_usuario,),
        ).fetchone()
        return int(fila["total"]) if fila else 0
    finally:
        conexion.close()


def resumen_inicio(id_usuario):
    """Calcula cifras reales del mes, últimos 6 meses y recomendación corta para Inicio."""
    mes_actual = date.today().strftime("%Y-%m")
    conexion = conectar()
    try:
        ing_mes = float(
            conexion.execute(
                "SELECT COALESCE(SUM(monto), 0) AS t FROM ingresos WHERE id_usuario = ? AND substr(fecha, 1, 7) = ?",
                (id_usuario, mes_actual),
            ).fetchone()["t"]
        )
        gas_mes = float(
            conexion.execute(
                "SELECT COALESCE(SUM(monto), 0) AS t FROM transacciones "
                "WHERE id_usuario = ? AND substr(fecha, 1, 7) = ? AND COALESCE(ajeno_negocio, 0) = 0",
                (id_usuario, mes_actual),
            ).fetchone()["t"]
        )
        ahorrado_metas = float(
            conexion.execute(
                "SELECT COALESCE(SUM(monto_ahorrado), 0) AS t FROM metas_ahorro WHERE id_usuario = ?",
                (id_usuario,),
            ).fetchone()["t"]
        )
        top_cat = conexion.execute(
            "SELECT c.nombre AS categoria, ROUND(SUM(t.monto), 2) AS total "
            "FROM transacciones t JOIN categorias c ON c.id = t.id_categoria "
            "WHERE t.id_usuario = ? AND substr(t.fecha, 1, 7) = ? AND COALESCE(t.ajeno_negocio, 0) = 0 "
            "GROUP BY c.nombre ORDER BY total DESC LIMIT 1",
            (id_usuario, mes_actual),
        ).fetchone()

        # Serie últimos 6 meses
        hoy = date.today().replace(day=1)
        meses = []
        cur = hoy
        for _ in range(6):
            meses.insert(0, cur.strftime("%Y-%m"))
            cur = (cur - timedelta(days=1)).replace(day=1)

        serie = []
        for m in meses:
            i_m = float(
                conexion.execute(
                    "SELECT COALESCE(SUM(monto), 0) AS t FROM ingresos WHERE id_usuario = ? AND substr(fecha, 1, 7) = ?",
                    (id_usuario, m),
                ).fetchone()["t"]
            )
            g_m = float(
                conexion.execute(
                    "SELECT COALESCE(SUM(monto), 0) AS t FROM transacciones "
                    "WHERE id_usuario = ? AND substr(fecha, 1, 7) = ? AND COALESCE(ajeno_negocio, 0) = 0",
                    (id_usuario, m),
                ).fetchone()["t"]
            )
            serie.append({"mes": m, "ingresos": round(i_m, 2), "gastos": round(g_m, 2)})

        balance = round(ing_mes - gas_mes, 2)
        if gas_mes == 0 and ing_mes == 0:
            recomendacion = "Registra tus movimientos diarios para recibir consejos personalizados."
        elif top_cat:
            recomendacion = f"Tu mayor rubro en {mes_actual} es {top_cat['categoria']} (${top_cat['total']:.2f})."
        else:
            recomendacion = f"Llevas un balance de ${balance:.2f} en {mes_actual}."

        return {
            "mes_actual": mes_actual,
            "ingresos_mes": round(ing_mes, 2),
            "gastos_mes": round(gas_mes, 2),
            "balance_mes": balance,
            "ahorrado_metas": round(ahorrado_metas, 2),
            "top_categoria": dict(top_cat) if top_cat else None,
            "serie_6_meses": serie,
            "recomendacion": recomendacion,
        }
    finally:
        conexion.close()