import calendar
import math
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import bcrypt

# Ruta a la base de datos: pocket/data/pocket.db
RUTA_DB = Path(__file__).resolve().parent.parent.parent / "data" / "pocket.db"

CATEGORIAS_PERSONAL = [
    "Comida y bebida",
    "Transporte",
    "Servicios basicos",
    "Educación y materiales",
    "Entretenimiento y salidas",
    "Ropa y compras personales",
    "Gastos medicos",
    "Hogar renta y ahorro",
]

CATEGORIAS_INGRESO_PERSONAL = [
    "Salario y quincena",
    "Trabajo independiente",
    "Negocio o ventas extra",
    "Remesas o apoyo familiar",
    "Reembolso o devolución",
    "Otro ingreso",
]

CATEGORIAS_INGRESO_NEGOCIO = [
    "Venta de productos",
    "Prestación de servicios",
    "Cobro de fiado o crédito",
    "Pedido por encargo",
    "Otro ingreso del negocio",
]

METODOS_PAGO = ["Efectivo", "Transferencia", "Tarjeta", "Chivo / QR", "Otro"]

# Tablas base (se crean solas si la app arranca desde cero en la nube)
SQL_TABLAS_BASE = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    usuario TEXT NOT NULL UNIQUE,
    "contraseña" TEXT NOT NULL,
    tipo_cuenta TEXT NOT NULL DEFAULT 'personal'
);

CREATE TABLE IF NOT EXISTS categorias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    tipo TEXT NOT NULL DEFAULT 'personal'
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
    try:
        columnas = [f["name"] for f in conexion.execute(f"PRAGMA table_info({tabla})").fetchall()]
        if columnas and columna not in columnas:
            conexion.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {definicion}")
    except sqlite3.Error:
        pass


def _asegurar_columna_tipo(conexion):
    columnas = [f["name"] for f in conexion.execute("PRAGMA table_info(usuarios)").fetchall()]
    if columnas and "tipo_cuenta" not in columnas:
        conexion.execute(
            "ALTER TABLE usuarios ADD COLUMN tipo_cuenta TEXT NOT NULL DEFAULT 'personal'"
        )
        conexion.commit()


def _asegurar_columnas_feria(conexion):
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


def _asegurar_categorias_base(conexion):
    try:
        columnas = [f["name"] for f in conexion.execute("PRAGMA table_info(categorias)").fetchall()]
        if "tipo" not in columnas:
            conexion.execute(
                "ALTER TABLE categorias ADD COLUMN tipo TEXT NOT NULL DEFAULT 'personal'"
            )
        existentes = {f["nombre"] for f in conexion.execute("SELECT nombre FROM categorias").fetchall()}
        for nombre in CATEGORIAS_PERSONAL:
            if nombre not in existentes:
                conexion.execute(
                    "INSERT INTO categorias (nombre, tipo) VALUES (?, 'personal')", (nombre,)
                )
        conexion.commit()
    except sqlite3.Error:
        conexion.rollback()


def _asegurar_categorias_negocio(conexion):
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
    """Abre la conexión a pocket.db y crea tablas base, migraciones e índices si faltan."""
    RUTA_DB.parent.mkdir(parents=True, exist_ok=True)
    conexion = sqlite3.connect(RUTA_DB)
    conexion.row_factory = sqlite3.Row
    conexion.executescript(SQL_TABLAS_BASE)
    conexion.executescript(SQL_TABLAS_NUEVAS)
    conexion.executescript(SQL_INGRESOS)
    conexion.executescript(SQL_TABLAS_FERIA)
    _asegurar_columna_tipo(conexion)
    _asegurar_categorias_base(conexion)
    _asegurar_categorias_negocio(conexion)
    _asegurar_columnas_feria(conexion)
    return conexion


def respaldar_bd():
    """Crea una copia diaria automática en data/backups/ y conserva las últimas 7."""
    if not RUTA_DB.exists():
        return None
    carpeta = RUTA_DB.parent / "backups"
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / f"pocket_{date.today().isoformat()}.db"
    if not destino.exists():
        origen = sqlite3.connect(RUTA_DB)
        copia = sqlite3.connect(destino)
        try:
            origen.backup(copia)
        finally:
            copia.close()
            origen.close()
    respaldos = sorted(carpeta.glob("pocket_*.db"), reverse=True)
    for viejo in respaldos[7:]:
        try:
            viejo.unlink()
        except OSError:
            pass
    return str(destino)


def registrar_usuario(nombre, usuario, contrasena, tipo_cuenta="personal"):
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
    conexion = conectar()
    try:
        conexion.execute("UPDATE usuarios SET tour_completado = 1 WHERE id = ?", (id_usuario,))
        conexion.commit()
    finally:
        conexion.close()


def _numero_positivo(valor):
    try:
        valor = float(valor)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(valor):
        return None
    valor = round(valor, 2)
    return valor if valor > 0 else None


def _mes_valido(mes):
    if mes is None:
        return date.today().strftime("%Y-%m")
    try:
        return datetime.strptime(str(mes), "%Y-%m").strftime("%Y-%m")
    except ValueError:
        return None


def _fecha_valida(fecha):
    if fecha is None:
        return date.today().isoformat()
    try:
        return datetime.strptime(str(fecha)[:10], "%Y-%m-%d").date().isoformat()
    except ValueError:
        return None


def _normalizar_texto(texto):
    import unicodedata

    t = unicodedata.normalize("NFD", str(texto or "").lower().strip())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def registrar_gasto(id_usuario, monto, descripcion, id_categoria, fecha=None):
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

    fecha_ok = _fecha_valida(fecha)
    if fecha_ok is None:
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
            (monto, descripcion, fecha_ok, id_categoria, id_usuario, ajeno),
        )
        conexion.commit()
        return True, "Gasto registrado correctamente."
    finally:
        conexion.close()


def listar_gastos(id_usuario):
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT t.id, t.fecha, t.monto, t.descripcion, t.id_categoria, c.nombre AS categoria, "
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


def obtener_gasto(id_usuario, id_gasto):
    conexion = conectar()
    try:
        fila = conexion.execute(
            "SELECT t.id, t.fecha, t.monto, t.descripcion, t.id_categoria, c.nombre AS categoria "
            "FROM transacciones t JOIN categorias c ON c.id = t.id_categoria "
            "WHERE t.id = ? AND t.id_usuario = ?",
            (id_gasto, id_usuario),
        ).fetchone()
        return dict(fila) if fila else None
    finally:
        conexion.close()


def actualizar_gasto(id_usuario, id_gasto, monto, descripcion, id_categoria, fecha):
    descripcion = (descripcion or "").strip()
    monto = _numero_positivo(monto)
    if monto is None:
        return False, "El monto debe ser mayor que cero."
    if not descripcion:
        return False, "La descripción no puede estar vacía."
    fecha_ok = _fecha_valida(fecha)
    if fecha_ok is None:
        return False, "La fecha debe tener formato AAAA-MM-DD."

    conexion = conectar()
    try:
        cat = conexion.execute("SELECT nombre FROM categorias WHERE id = ?", (id_categoria,)).fetchone()
        if cat is None:
            return False, "La categoría no existe."
        ajeno = 1 if cat["nombre"] == "Gasto ajeno al negocio" else 0
        cursor = conexion.execute(
            "UPDATE transacciones SET monto = ?, descripcion = ?, fecha = ?, id_categoria = ?, ajeno_negocio = ? "
            "WHERE id = ? AND id_usuario = ?",
            (monto, descripcion, fecha_ok, id_categoria, ajeno, id_gasto, id_usuario),
        )
        conexion.commit()
        if cursor.rowcount == 0:
            return False, "El gasto no existe."
        return True, "Gasto actualizado."
    finally:
        conexion.close()


def borrar_gasto(id_usuario, id_gasto):
    conexion = conectar()
    try:
        cursor = conexion.execute(
            "DELETE FROM transacciones WHERE id = ? AND id_usuario = ?",
            (id_gasto, id_usuario),
        )
        conexion.commit()
        if cursor.rowcount == 0:
            return False, "El gasto no existe."
        return True, "Gasto eliminado."
    finally:
        conexion.close()


def aprender_clasificacion(id_usuario, tipo_cuenta, descripcion, id_categoria):
    clave = _normalizar_texto(descripcion)
    if len(clave) < 2:
        return
    cuenta = "negocio" if tipo_cuenta == "negocio" else "personal"
    conexion = conectar()
    try:
        conexion.execute(
            "INSERT INTO clasificador_aprendizaje (id_usuario, tipo_cuenta, texto_normalizado, id_categoria, peso) "
            "VALUES (?, ?, ?, ?, 1) "
            "ON CONFLICT(id_usuario, tipo_cuenta, texto_normalizado) "
            "DO UPDATE SET id_categoria = excluded.id_categoria, peso = clasificador_aprendizaje.peso + 1",
            (id_usuario, cuenta, clave, id_categoria),
        )
        conexion.commit()
    finally:
        conexion.close()


def buscar_clasificacion_aprendida(id_usuario, tipo_cuenta, descripcion):
    clave = _normalizar_texto(descripcion)
    if len(clave) < 2:
        return None
    cuenta = "negocio" if tipo_cuenta == "negocio" else "personal"
    conexion = conectar()
    try:
        fila = conexion.execute(
            "SELECT c.nombre AS categoria FROM clasificador_aprendizaje a "
            "JOIN categorias c ON c.id = a.id_categoria "
            "WHERE a.id_usuario = ? AND a.tipo_cuenta = ? AND a.texto_normalizado = ? "
            "ORDER BY a.peso DESC LIMIT 1",
            (id_usuario, cuenta, clave),
        ).fetchone()
        return fila["categoria"] if fila else None
    finally:
        conexion.close()


def listar_categorias(tipo="personal"):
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


def guardar_presupuesto(id_usuario, id_categoria, limite, mes=None):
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


def copiar_presupuestos_mes_anterior(id_usuario, mes_destino=None):
    mes_destino = _mes_valido(mes_destino)
    if mes_destino is None:
        return False, "Mes destino inválido."
    anio, mes_n = map(int, mes_destino.split("-"))
    mes_ant = f"{anio - 1}-12" if mes_n == 1 else f"{anio}-{mes_n - 1:02d}"

    conexion = conectar()
    try:
        anteriores = conexion.execute(
            "SELECT id_categoria, limite FROM presupuestos WHERE id_usuario = ? AND mes = ?",
            (id_usuario, mes_ant),
        ).fetchall()
        if not anteriores:
            return False, f"No hay presupuestos guardados en {mes_ant} para copiar."
        copiados = 0
        for row in anteriores:
            cur = conexion.execute(
                "INSERT OR IGNORE INTO presupuestos (id_usuario, id_categoria, limite, mes) "
                "VALUES (?, ?, ?, ?)",
                (id_usuario, row["id_categoria"], row["limite"], mes_destino),
            )
            copiados += cur.rowcount
        conexion.commit()
        if copiados == 0:
            return True, f"Ya tenías todos los presupuestos de {mes_ant} en {mes_destino}."
        return True, f"Se copiaron {copiados} presupuesto(s) desde {mes_ant}."
    finally:
        conexion.close()


def sugerir_limites_presupuesto(id_usuario, tipo_cuenta="personal"):
    hoy = date.today()
    hace_90 = (hoy - timedelta(days=90)).isoformat()
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT c.id AS id_categoria, c.nombre AS categoria, "
            "ROUND(SUM(t.monto) / 3.0, 2) AS promedio_mensual "
            "FROM transacciones t "
            "JOIN categorias c ON c.id = t.id_categoria "
            "WHERE t.id_usuario = ? AND t.fecha >= ? AND COALESCE(t.ajeno_negocio, 0) = 0 "
            "AND c.tipo = ? "
            "GROUP BY c.id, c.nombre ORDER BY promedio_mensual DESC",
            (id_usuario, hace_90, tipo_cuenta),
        ).fetchall()
        sugerencias = []
        for f in filas:
            prom = float(f["promedio_mensual"] or 0.0)
            if prom <= 0:
                continue
            sugerido = max(10.0, math.ceil((prom * 1.10) / 5.0) * 5.0)
            sugerencias.append(
                {
                    "id_categoria": f["id_categoria"],
                    "categoria": f["categoria"],
                    "promedio_mensual": prom,
                    "limite_sugerido": round(sugerido, 2),
                }
            )
        return sugerencias
    finally:
        conexion.close()


def crear_meta(id_usuario, nombre, monto_objetivo, fecha_limite=""):
    nombre = (nombre or "").strip()
    if not nombre:
        return False, "La meta necesita un nombre."
    monto_objetivo = _numero_positivo(monto_objetivo)
    if monto_objetivo is None:
        return False, "El monto objetivo debe ser un número mayor que cero."

    fl = (fecha_limite or "").strip()
    if fl and _fecha_valida(fl) is None:
        return False, "La fecha límite debe tener formato AAAA-MM-DD."

    conexion = conectar()
    try:
        if conexion.execute("SELECT 1 FROM usuarios WHERE id = ?", (id_usuario,)).fetchone() is None:
            return False, "El usuario no existe."
        conexion.execute(
            "INSERT INTO metas_ahorro (id_usuario, nombre, monto_objetivo, fecha_creacion, fecha_limite) "
            "VALUES (?, ?, ?, ?, ?)",
            (id_usuario, nombre, monto_objetivo, date.today().isoformat(), fl),
        )
        conexion.commit()
        return True, "Meta creada correctamente."
    finally:
        conexion.close()


def listar_metas(id_usuario):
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


def listar_abonos_meta(id_usuario, id_meta):
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT id, monto, nota, fecha FROM abonos_meta "
            "WHERE id_usuario = ? AND id_meta = ? ORDER BY fecha DESC, id DESC",
            (id_usuario, id_meta),
        ).fetchall()
        return [dict(f) for f in filas]
    finally:
        conexion.close()


def borrar_meta(id_usuario, id_meta):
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
    descripcion = (descripcion or "").strip()
    monto = _numero_positivo(monto)
    if monto is None:
        return False, "El monto debe ser un número mayor que cero."
    if not descripcion:
        return False, "La descripción no puede estar vacía."

    fecha_ok = _fecha_valida(fecha)
    if fecha_ok is None:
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
                fecha_ok,
                (categoria or "General").strip(),
                (metodo_pago or "Efectivo").strip(),
                (cliente or "").strip(),
                "negocio" if tipo_cuenta == "negocio" else "personal",
            ),
        )
        conexion.commit()
        return True, "Ingreso registrado correctamente."
    finally:
        conexion.close()


def listar_ingresos(id_usuario):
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


def actualizar_ingreso(id_usuario, id_ingreso, monto, descripcion, fecha, categoria="General", metodo_pago="Efectivo", cliente=""):
    descripcion = (descripcion or "").strip()
    monto = _numero_positivo(monto)
    if monto is None:
        return False, "El monto debe ser mayor que cero."
    if not descripcion:
        return False, "La descripción no puede estar vacía."
    fecha_ok = _fecha_valida(fecha)
    if fecha_ok is None:
        return False, "La fecha debe tener formato AAAA-MM-DD."

    conexion = conectar()
    try:
        cursor = conexion.execute(
            "UPDATE ingresos SET monto = ?, descripcion = ?, fecha = ?, categoria = ?, metodo_pago = ?, cliente = ? "
            "WHERE id = ? AND id_usuario = ?",
            (
                monto,
                descripcion,
                fecha_ok,
                (categoria or "General").strip(),
                (metodo_pago or "Efectivo").strip(),
                (cliente or "").strip(),
                id_ingreso,
                id_usuario,
            ),
        )
        conexion.commit()
        if cursor.rowcount == 0:
            return False, "El registro no existe."
        return True, "Ingreso actualizado."
    finally:
        conexion.close()


def borrar_ingreso(id_usuario, id_ingreso):
    conexion = conectar()
    try:
        cursor = conexion.execute(
            "DELETE FROM ingresos WHERE id = ? AND id_usuario = ?",
            (id_ingreso, id_usuario),
        )
        conexion.commit()
        if cursor.rowcount == 0:
            return False, "La venta o ingreso no existe."
        return True, "Registro eliminado."
    finally:
        conexion.close()


def siguiente_fecha_recurrente(fecha_iso, frecuencia, dia_cobro=1):
    base = datetime.strptime(str(fecha_iso)[:10], "%Y-%m-%d").date()
    if frecuencia == "semanal":
        return (base + timedelta(days=7)).isoformat()
    if frecuencia == "quincenal":
        return (base + timedelta(days=15)).isoformat()
    if frecuencia == "anual":
        anio = base.year + 1
        ultimo = calendar.monthrange(anio, base.month)[1]
        return date(anio, base.month, min(dia_cobro or base.day, ultimo)).isoformat()
    anio = base.year + (1 if base.month == 12 else 0)
    mes = 1 if base.month == 12 else base.month + 1
    ultimo = calendar.monthrange(anio, mes)[1]
    return date(anio, mes, min(dia_cobro or base.day, ultimo)).isoformat()


def crear_recurrente(
    id_usuario,
    nombre,
    monto,
    id_categoria,
    frecuencia="mensual",
    proximo_cobro=None,
    auto_generar=False,
    tipo_cuenta="personal",
):
    nombre = (nombre or "").strip()
    monto = _numero_positivo(monto)
    if not nombre:
        return False, "Escribe el nombre del pago recurrente."
    if monto is None:
        return False, "El monto debe ser mayor que cero."
    if frecuencia not in ("semanal", "quincenal", "mensual", "anual"):
        return False, "Frecuencia no válida."
    fecha_ok = _fecha_valida(proximo_cobro)
    if fecha_ok is None:
        return False, "Fecha de próximo cobro inválida."
    dia = int(fecha_ok[8:10])

    conexion = conectar()
    try:
        if conexion.execute("SELECT 1 FROM categorias WHERE id = ?", (id_categoria,)).fetchone() is None:
            return False, "La categoría no existe."
        conexion.execute(
            "INSERT INTO pagos_recurrentes "
            "(id_usuario, tipo_cuenta, nombre, monto, id_categoria, frecuencia, dia_cobro, proximo_cobro, auto_generar, activo) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
            (
                id_usuario,
                "negocio" if tipo_cuenta == "negocio" else "personal",
                nombre,
                monto,
                id_categoria,
                frecuencia,
                dia,
                fecha_ok,
                1 if auto_generar else 0,
            ),
        )
        conexion.commit()
        return True, "Pago recurrente guardado."
    finally:
        conexion.close()


def listar_recurrentes(id_usuario, solo_activos=False):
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


def alternar_recurrente(id_usuario, id_rec, activo):
    conexion = conectar()
    try:
        cursor = conexion.execute(
            "UPDATE pagos_recurrentes SET activo = ? WHERE id = ? AND id_usuario = ?",
            (1 if activo else 0, id_rec, id_usuario),
        )
        conexion.commit()
        return (cursor.rowcount > 0), ("Pago reactivado." if activo else "Pago pausado.")
    finally:
        conexion.close()


def actualizar_recurrente(id_usuario, id_rec, nombre, monto, id_categoria, frecuencia, proximo_cobro, auto_generar):
    nombre = (nombre or "").strip()
    monto = _numero_positivo(monto)
    if not nombre or monto is None:
        return False, "Nombre y monto válido son obligatorios."
    fecha_ok = _fecha_valida(proximo_cobro)
    if fecha_ok is None:
        return False, "Fecha inválida."
    dia = int(fecha_ok[8:10])
    conexion = conectar()
    try:
        cur = conexion.execute(
            "UPDATE pagos_recurrentes SET nombre=?, monto=?, id_categoria=?, frecuencia=?, dia_cobro=?, proximo_cobro=?, auto_generar=? "
            "WHERE id=? AND id_usuario=?",
            (nombre, monto, id_categoria, frecuencia, dia, fecha_ok, 1 if auto_generar else 0, id_rec, id_usuario),
        )
        conexion.commit()
        return (cur.rowcount > 0), "Pago recurrente actualizado."
    finally:
        conexion.close()


def borrar_recurrente(id_usuario, id_rec):
    conexion = conectar()
    try:
        cur = conexion.execute(
            "DELETE FROM pagos_recurrentes WHERE id = ? AND id_usuario = ?",
            (id_rec, id_usuario),
        )
        conexion.commit()
        return (cur.rowcount > 0), "Pago recurrente eliminado."
    finally:
        conexion.close()


def registrar_cobro_recurrente(id_usuario, id_rec):
    conexion = conectar()
    try:
        rec = conexion.execute(
            "SELECT * FROM pagos_recurrentes WHERE id = ? AND id_usuario = ?",
            (id_rec, id_usuario),
        ).fetchone()
        if rec is None:
            return False, "Pago recurrente no encontrado."
        hoy_str = date.today().isoformat()
        conexion.execute(
            "INSERT INTO transacciones (monto, descripcion, fecha, id_categoria, id_usuario, ajeno_negocio) "
            "VALUES (?, ?, ?, ?, ?, 0)",
            (rec["monto"], f"{rec['nombre']} (Recurrente)", hoy_str, rec["id_categoria"], id_usuario),
        )
        nuevo_prox = siguiente_fecha_recurrente(rec["proximo_cobro"], rec["frecuencia"], rec["dia_cobro"])
        conexion.execute(
            "UPDATE pagos_recurrentes SET proximo_cobro = ?, ultimo_generado = ? WHERE id = ?",
            (nuevo_prox, hoy_str, id_rec),
        )
        conexion.commit()
        return True, f"Cobro de '{rec['nombre']}' registrado. Próximo: {nuevo_prox}."
    finally:
        conexion.close()


def crear_cuenta_cobrar(id_usuario, cliente, concepto, monto, fecha_vencimiento):
    cliente = (cliente or "").strip()
    concepto = (concepto or "").strip()
    monto = _numero_positivo(monto)
    fecha_ok = _fecha_valida(fecha_vencimiento)
    if not cliente or not concepto or monto is None or fecha_ok is None:
        return False, "Completa cliente, concepto, monto positivo y fecha válida."
    conexion = conectar()
    try:
        conexion.execute(
            "INSERT INTO cuentas_por_cobrar (id_usuario, cliente, concepto, monto, fecha_vencimiento) "
            "VALUES (?, ?, ?, ?, ?)",
            (id_usuario, cliente, concepto, monto, fecha_ok),
        )
        conexion.commit()
        return True, "Cuenta por cobrar (fiado) registrada."
    finally:
        conexion.close()


def listar_cuentas_cobrar(id_usuario):
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT * FROM cuentas_por_cobrar WHERE id_usuario = ? ORDER BY pagada ASC, fecha_vencimiento ASC",
            (id_usuario,),
        ).fetchall()
        return [dict(f) for f in filas]
    finally:
        conexion.close()


def marcar_cuenta_cobrar_pagada(id_usuario, id_cuenta, registrar_como_venta=True):
    conexion = conectar()
    try:
        fila = conexion.execute(
            "SELECT * FROM cuentas_por_cobrar WHERE id = ? AND id_usuario = ?",
            (id_cuenta, id_usuario),
        ).fetchone()
        if fila is None:
            return False, "Registro no encontrado."
        if fila["pagada"]:
            return False, "Esta cuenta ya estaba cobrada."
        hoy = date.today().isoformat()
        conexion.execute(
            "UPDATE cuentas_por_cobrar SET pagada = 1, fecha_pago = ? WHERE id = ?",
            (hoy, id_cuenta),
        )
        if registrar_como_venta:
            conexion.execute(
                "INSERT INTO ingresos (id_usuario, monto, descripcion, fecha, categoria, metodo_pago, cliente, tipo_cuenta) "
                "VALUES (?, ?, ?, ?, 'Cobro de fiado o crédito', 'Efectivo', ?, 'negocio')",
                (id_usuario, fila["monto"], f"Cobro fiado: {fila['concepto']}", hoy, fila["cliente"]),
            )
        conexion.commit()
        return True, "Cobro registrado y sumado a tus ingresos."
    finally:
        conexion.close()


def borrar_cuenta_cobrar(id_usuario, id_cuenta):
    conexion = conectar()
    try:
        cur = conexion.execute("DELETE FROM cuentas_por_cobrar WHERE id = ? AND id_usuario = ?", (id_cuenta, id_usuario))
        conexion.commit()
        return (cur.rowcount > 0), "Cuenta eliminada."
    finally:
        conexion.close()


def crear_cuenta_pagar(id_usuario, proveedor, concepto, monto, fecha_vencimiento):
    proveedor = (proveedor or "").strip()
    concepto = (concepto or "").strip()
    monto = _numero_positivo(monto)
    fecha_ok = _fecha_valida(fecha_vencimiento)
    if not proveedor or not concepto or monto is None or fecha_ok is None:
        return False, "Completa proveedor, concepto, monto positivo y fecha válida."
    conexion = conectar()
    try:
        conexion.execute(
            "INSERT INTO cuentas_por_pagar (id_usuario, proveedor, concepto, monto, fecha_vencimiento) "
            "VALUES (?, ?, ?, ?, ?)",
            (id_usuario, proveedor, concepto, monto, fecha_ok),
        )
        conexion.commit()
        return True, "Cuenta por pagar registrada."
    finally:
        conexion.close()


def listar_cuentas_pagar(id_usuario):
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT * FROM cuentas_por_pagar WHERE id_usuario = ? ORDER BY pagada ASC, fecha_vencimiento ASC",
            (id_usuario,),
        ).fetchall()
        return [dict(f) for f in filas]
    finally:
        conexion.close()


def marcar_cuenta_pagar_pagada(id_usuario, id_cuenta):
    conexion = conectar()
    try:
        fila = conexion.execute(
            "SELECT * FROM cuentas_por_pagar WHERE id = ? AND id_usuario = ?",
            (id_cuenta, id_usuario),
        ).fetchone()
        if fila is None:
            return False, "Registro no encontrado."
        if fila["pagada"]:
            return False, "Esta cuenta ya estaba pagada."
        hoy = date.today().isoformat()
        conexion.execute(
            "UPDATE cuentas_por_pagar SET pagada = 1, fecha_pago = ? WHERE id = ?",
            (hoy, id_cuenta),
        )
        conexion.commit()
        return True, "Cuenta marcada como pagada."
    finally:
        conexion.close()


def borrar_cuenta_pagar(id_usuario, id_cuenta):
    conexion = conectar()
    try:
        cur = conexion.execute("DELETE FROM cuentas_por_pagar WHERE id = ? AND id_usuario = ?", (id_cuenta, id_usuario))
        conexion.commit()
        return (cur.rowcount > 0), "Cuenta eliminada."
    finally:
        conexion.close()


def crear_alerta_si_nueva(id_usuario, tipo, titulo, mensaje, severidad="info", referencia_clave=""):
    conexion = conectar()
    try:
        if referencia_clave:
            existe = conexion.execute(
                "SELECT 1 FROM alertas WHERE id_usuario = ? AND referencia_clave = ?",
                (id_usuario, referencia_clave),
            ).fetchone()
            if existe:
                return False
        conexion.execute(
            "INSERT INTO alertas (id_usuario, tipo, titulo, mensaje, severidad, leida, fecha, referencia_clave) "
            "VALUES (?, ?, ?, ?, ?, 0, ?, ?)",
            (id_usuario, tipo, titulo, mensaje, severidad, date.today().isoformat(), referencia_clave),
        )
        conexion.commit()
        return True
    finally:
        conexion.close()


def listar_alertas(id_usuario):
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT * FROM alertas WHERE id_usuario = ? ORDER BY leida ASC, fecha DESC, id DESC LIMIT 60",
            (id_usuario,),
        ).fetchall()
        return [dict(f) for f in filas]
    finally:
        conexion.close()


def contar_alertas_no_leidas(id_usuario):
    conexion = conectar()
    try:
        fila = conexion.execute(
            "SELECT COUNT(*) AS total FROM alertas WHERE id_usuario = ? AND leida = 0",
            (id_usuario,),
        ).fetchone()
        return int(fila["total"]) if fila else 0
    finally:
        conexion.close()


def marcar_alerta_leida(id_usuario, id_alerta):
    conexion = conectar()
    try:
        conexion.execute("UPDATE alertas SET leida = 1 WHERE id = ? AND id_usuario = ?", (id_alerta, id_usuario))
        conexion.commit()
    finally:
        conexion.close()


def marcar_todas_alertas_leidas(id_usuario):
    conexion = conectar()
    try:
        conexion.execute("UPDATE alertas SET leida = 1 WHERE id_usuario = ?", (id_usuario,))
        conexion.commit()
    finally:
        conexion.close()


def actualizar_preferencias_alertas(id_usuario, a80, a100, arec, amet, ainu, hora):
    conexion = conectar()
    try:
        conexion.execute(
            "UPDATE usuarios SET alerta_80=?, alerta_100=?, alerta_recurrentes=?, "
            "alerta_metas=?, alerta_inusual=?, hora_recordatorio=? WHERE id=?",
            (1 if a80 else 0, 1 if a100 else 0, 1 if arec else 0, 1 if amet else 0, 1 if ainu else 0, hora, id_usuario),
        )
        conexion.commit()
        return True, "Preferencias de alertas guardadas."
    finally:
        conexion.close()


def guardar_mensaje_chat(id_usuario, rol, mensaje, fuente="local"):
    conexion = conectar()
    try:
        conexion.execute(
            "INSERT INTO chat_asistente (id_usuario, rol, mensaje, fuente) VALUES (?, ?, ?, ?)",
            (id_usuario, rol, mensaje, fuente),
        )
        conexion.commit()
    finally:
        conexion.close()


def listar_chat(id_usuario):
    conexion = conectar()
    try:
        filas = conexion.execute(
            "SELECT id, rol, mensaje, fuente, creado_en FROM chat_asistente "
            "WHERE id_usuario = ? ORDER BY id ASC LIMIT 50",
            (id_usuario,),
        ).fetchall()
        return [dict(f) for f in filas]
    finally:
        conexion.close()


def limpiar_chat(id_usuario):
    conexion = conectar()
    try:
        conexion.execute("DELETE FROM chat_asistente WHERE id_usuario = ?", (id_usuario,))
        conexion.commit()
    finally:
        conexion.close()


def actualizar_perfil_usuario(id_usuario, nuevo_nombre):
    nuevo_nombre = (nuevo_nombre or "").strip()
    if len(nuevo_nombre) < 2:
        return False, "Escribe un nombre válido (mínimo 2 caracteres)."
    conexion = conectar()
    try:
        conexion.execute("UPDATE usuarios SET nombre = ? WHERE id = ?", (nuevo_nombre, id_usuario))
        conexion.commit()
        return True, "Nombre actualizado."
    finally:
        conexion.close()


def cambiar_contrasena(id_usuario, clave_actual, clave_nueva):
    if not clave_actual or not clave_nueva:
        return False, "Completa la contraseña actual y la nueva."
    if len(clave_nueva) < 6:
        return False, "La nueva contraseña debe tener al menos 6 caracteres."
    if len(clave_nueva.encode("utf-8")) > 72:
        return False, "La contraseña es demasiado larga."

    conexion = conectar()
    try:
        fila = conexion.execute('SELECT "contraseña" AS hash FROM usuarios WHERE id = ?', (id_usuario,)).fetchone()
        if fila is None or not bcrypt.checkpw(clave_actual.encode("utf-8"), fila["hash"].encode("utf-8")):
            return False, "La contraseña actual no coincide."
        nuevo_hash = bcrypt.hashpw(clave_nueva.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        conexion.execute('UPDATE usuarios SET "contraseña" = ? WHERE id = ?', (nuevo_hash, id_usuario))
        conexion.commit()
        return True, "Contraseña actualizada correctamente."
    finally:
        conexion.close()


def cambiar_tipo_cuenta(id_usuario, nuevo_tipo):
    tipo = "negocio" if nuevo_tipo == "negocio" else "personal"
    conexion = conectar()
    try:
        conexion.execute("UPDATE usuarios SET tipo_cuenta = ? WHERE id = ?", (tipo, id_usuario))
        conexion.commit()
        return True, f"Cuenta cambiada a modo {tipo}."
    finally:
        conexion.close()


def actualizar_tema_usuario(id_usuario, tema):
    t = tema if tema in ("auto", "oscuro", "claro") else "auto"
    conexion = conectar()
    try:
        conexion.execute("UPDATE usuarios SET tema = ? WHERE id = ?", (t, id_usuario))
        conexion.commit()
        return True, "Preferencia de apariencia guardada."
    finally:
        conexion.close()


def exportar_todo_usuario(id_usuario):
    conexion = conectar()
    try:
        usuario = conexion.execute(
            "SELECT id, nombre, usuario, tipo_cuenta, moneda FROM usuarios WHERE id = ?",
            (id_usuario,),
        ).fetchone()
        return {
            "usuario": dict(usuario) if usuario else {},
            "gastos": listar_gastos(id_usuario),
            "ingresos": listar_ingresos(id_usuario),
            "presupuestos": [
                dict(r)
                for r in conexion.execute(
                    "SELECT p.*, c.nombre AS categoria FROM presupuestos p JOIN categorias c ON c.id=p.id_categoria WHERE p.id_usuario=?",
                    (id_usuario,),
                ).fetchall()
            ],
            "metas": listar_metas(id_usuario),
            "recurrentes": listar_recurrentes(id_usuario),
            "cuentas_por_cobrar": listar_cuentas_cobrar(id_usuario),
            "cuentas_por_pagar": listar_cuentas_pagar(id_usuario),
        }
    finally:
        conexion.close()


def eliminar_cuenta_usuario(id_usuario, contrasena):
    if not contrasena:
        return False, "Ingresa tu contraseña para confirmar."
    conexion = conectar()
    try:
        fila = conexion.execute('SELECT "contraseña" AS hash FROM usuarios WHERE id = ?', (id_usuario,)).fetchone()
        if fila is None or not bcrypt.checkpw(contrasena.encode("utf-8"), fila["hash"].encode("utf-8")):
            return False, "Contraseña incorrecta."
        for tabla in (
            "abonos_meta",
            "pagos_recurrentes",
            "alertas",
            "cuentas_por_cobrar",
            "cuentas_por_pagar",
            "chat_asistente",
            "clasificador_aprendizaje",
            "presupuestos",
            "metas_ahorro",
            "transacciones",
            "ingresos",
        ):
            conexion.execute(f"DELETE FROM {tabla} WHERE id_usuario = ?", (id_usuario,))
        conexion.execute("DELETE FROM usuarios WHERE id = ?", (id_usuario,))
        conexion.commit()
        return True, "Tu cuenta y todos tus datos fueron eliminados."
    finally:
        conexion.close()


def resumen_inicio(id_usuario):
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