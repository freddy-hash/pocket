import re
import unicodedata

GENERICAS = ["mercaderia", "inventario", "proveedor", "insumos", "materiales", "productos", "materia prima"]

# Cuenta personal: (parte del nombre de la categoría, palabras clave)
PERSONAL = [
    ("transporte", ["gasolina", "bus", "taxi", "uber", "pasaje", "combustible", "parqueo", "estacionamiento", "diesel", "moto", "peaje"]),
    ("hogar", ["renta", "alquiler", "hipoteca", "ahorro", "condominio", "mueble"]),
    ("servicios", ["luz", "agua", "internet", "telefono", "celular", "cable", "energia", "recarga", "gas", "wifi"]),
    ("educ", ["libro", "cuaderno", "matricula", "colegiatura", "curso", "universidad", "escuela", "utiles", "lapiz", "papeleria", "fotocopia"]),
    ("entreten", ["cine", "pelicula", "netflix", "spotify", "salida", "fiesta", "concierto", "bar", "discoteca", "videojuego", "juego", "paseo", "viaje"]),
    ("ropa", ["ropa", "camisa", "pantalon", "zapato", "tenis", "vestido", "blusa", "chumpa", "calzado", "accesorios", "perfume"]),
    ("medic", ["medicina", "doctor", "medico", "consulta", "farmacia", "hospital", "dentista", "pastilla", "examen", "laboratorio", "clinica", "vitaminas"]),
    ("comida", ["comida", "verdura", "fruta", "pupusa", "almuerzo", "cena", "desayuno", "pollo", "carne", "pan", "super", "supermercado", "restaurante", "cafe", "refresco", "bebida", "pizza", "hamburguesa", "mercado", "tortilla", "leche", "huevo", "queso", "arroz", "frijol"]),
]

# Cuenta negocio: rubros que valen para cualquier tipo de negocio
NEGOCIO_GENERAL = [
    ("servicios", ["luz", "agua", "internet", "telefono", "energia", "wifi", "recarga"]),
    ("alquiler", ["alquiler", "renta", "arrendamiento"]),
    ("sueldos", ["sueldo", "salario", "planilla", "empleado", "empleada", "quincena", "comision", "bono", "vendedor", "vendedora"]),
    ("transporte", ["gasolina", "combustible", "flete", "envio", "entrega", "delivery", "taxi", "transporte", "moto"]),
    ("publicidad", ["publicidad", "anuncio", "facebook", "instagram", "tiktok", "volante", "rotulo", "marketing", "promocion", "afiche"]),
    ("impuestos", ["impuesto", "iva", "permiso", "alcaldia", "multa", "contador", "contabilidad"]),
    ("equipo", ["reparacion", "mantenimiento", "equipo", "computadora", "laptop", "maquina", "impresora", "herramienta", "mueble", "estante", "registradora"]),
]

# Mercadería típica según el tipo de negocio
INVENTARIO = {
    "ropa": ["ropa", "tela", "camisa", "pantalon", "zapato", "vestido", "blusa", "accesorios", "bolso", "calzado", "chumpa", "jeans", "uniforme", "perchero", "etiqueta"],
    "restaurante": ["verdura", "carne", "pollo", "harina", "aceite", "ingredientes", "fruta", "queso", "arroz", "frijol", "pan", "leche", "huevo", "tortilla", "cafe", "azucar", "especias", "bebida", "refresco", "desechables", "gas", "comida", "pupusa"],
    "abarrotes": ["abarrotes", "refresco", "snack", "galleta", "lacteos", "leche", "huevo", "arroz", "frijol", "azucar", "aceite", "harina", "bebida", "dulce", "pan", "jabon", "detergente", "papel", "verdura", "fruta", "cerveza", "embutidos"],
    "frutas": ["verdura", "fruta", "tomate", "cebolla", "papa", "limon", "aguacate", "banano", "platano", "cosecha", "bolsa", "caja"],
    "belleza": ["shampoo", "tinte", "esmalte", "crema", "gel", "cera", "secadora", "plancha", "tijeras", "unas", "maquillaje", "toalla", "navaja"],
    "tecnologia": ["repuesto", "pantalla", "cable", "cargador", "celular", "bateria", "accesorios", "soldadura", "herramienta", "componentes", "chip"],
    "servicios": ["papeleria", "software", "licencia", "hosting", "dominio", "suscripcion", "oficina", "tinta", "toner", "capacitacion", "curso", "certificacion"],
    "otro": [],
}

# Gastos que casi siempre son personales, no de un negocio
PERSONALES_PURAS = [
    "netflix", "spotify", "cine", "pelicula", "farmacia", "medicina", "doctor", "dentista",
    "fiesta", "concierto", "videojuego", "gimnasio", "colegiatura", "matricula",
]


def _norm(texto):
    """Minúsculas y sin tildes."""
    texto = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _hallar(tokens, texto, palabras):
    """Devuelve la palabra del texto que coincide con alguna de la lista, o None."""
    for kw in palabras:
        if " " in kw:
            if kw in texto:
                return kw
            continue
        for t in tokens:
            if t == kw or t == kw + "s" or t == kw + "es":
                return t
    return None


def _buscar(nombres, parte):
    """Primera categoría cuyo nombre contiene esa parte."""
    for n in nombres:
        if parte in _norm(n):
            return n
    return None


def _grupo(tipo):
    t = _norm(tipo)
    for clave in ("ropa", "restaurante", "abarrotes", "frutas", "belleza", "tecnologia", "servicios"):
        if clave in t:
            return clave
    return "otro"


def sugerir(descripcion, nombres, negocio=False, tipo_negocio=None):
    """Devuelve {'categoria': nombre o None, 'ajeno': bool, 'palabra': palabra detectada o None}."""
    texto = _norm(descripcion)
    tokens = re.findall(r"[a-z0-9]+", texto)
    resultado = {"categoria": None, "ajeno": False, "palabra": None}
    if not tokens:
        return resultado

    if not negocio:
        for parte, palabras in PERSONAL:
            palabra = _hallar(tokens, texto, palabras)
            categoria = _buscar(nombres, parte) if palabra else None
            if categoria:
                return {"categoria": categoria, "ajeno": False, "palabra": palabra}
        return resultado

    for parte, palabras in NEGOCIO_GENERAL:
        palabra = _hallar(tokens, texto, palabras)
        categoria = _buscar(nombres, parte) if palabra else None
        if categoria:
            return {"categoria": categoria, "ajeno": False, "palabra": palabra}

    grupo = _grupo(tipo_negocio)
    propias = INVENTARIO.get(grupo, []) + GENERICAS
    palabra = _hallar(tokens, texto, propias)
    categoria = _buscar(nombres, "inventario") if palabra else None
    if categoria:
        return {"categoria": categoria, "ajeno": False, "palabra": palabra}

    if grupo != "otro":
        ajenas = set(PERSONALES_PURAS)
        for otro, lista in INVENTARIO.items():
            if otro != grupo:
                ajenas.update(lista)
        ajenas -= set(propias)
        palabra = _hallar(tokens, texto, sorted(ajenas))
        categoria = _buscar(nombres, "ajeno") if palabra else None
        if categoria:
            return {"categoria": categoria, "ajeno": True, "palabra": palabra}

    return resultado