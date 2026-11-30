import calendar
import math
import os
import re
import unicodedata
from datetime import date, datetime

from src.database import db


def _clave_gemini():
    clave = os.getenv("GEMINI_API_KEY", "").strip()
    if clave:
        return clave
    try:
        import streamlit as st

        return str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        return ""


def gemini_disponible():
    return bool(_clave_gemini())


def procesar_recurrentes_pendientes(id_usuario):
    """Genera gastos vencidos si auto_generar=1 y avisa de los próximos a vencer."""
    hoy = date.today().isoformat()
    recurrentes = db.listar_recurrentes(id_usuario, solo_activos=True)
    generados = 0
    for rec in recurrentes:
        prox = str(rec.get("proximo_cobro", ""))[:10]
        if not prox:
            continue
        if rec.get("auto_generar") == 1 and prox <= hoy:
            ok, _ = db.registrar_cobro_recurrente(id_usuario, rec["id"])
            if ok:
                generados += 1
                db.crear_alerta_si_nueva(
                    id_usuario,
                    "recurrente",
                    f"Pago recurrente aplicado: {rec['nombre']}",
                    f"Se registró automáticamente ${rec['monto']:,.2f} en {rec['categoria']}.",
                    severidad="info",
                    referencia_clave=f"rec_auto_{rec['id']}_{prox}",
                )
        else:
            try:
                dias = (datetime.strptime(prox, "%Y-%m-%d").date() - date.today()).days
            except ValueError:
                continue
            if 0 <= dias <= 3:
                db.crear_alerta_si_nueva(
                    id_usuario,
                    "recurrente",
                    f"Próximo pago: {rec['nombre']}",
                    f"Vence en {dias} día(s) ({prox}) por ${rec['monto']:,.2f}.",
                    severidad="warning" if dias == 0 else "info",
                    referencia_clave=f"rec_aviso_{rec['id']}_{prox}",
                )
    return generados


def evaluar_alertas(id_usuario):
    """Evalúa presupuestos (80%/100%), metas cerca de completarse y gastos inusuales."""
    prefs = db.obtener_preferencias_usuario(id_usuario)
    mes = date.today().strftime("%Y-%m")
    gastos = db.listar_gastos(id_usuario)
    presupuestos = db.listar_presupuestos(id_usuario, mes=mes)

    gasto_cat_mes = {}
    historial_cat = {}
    for g in gastos:
        cat = g["categoria"]
        if str(g["fecha"]).startswith(mes) and not g.get("ajeno_negocio"):
            gasto_cat_mes[cat] = gasto_cat_mes.get(cat, 0.0) + float(g["monto"])
        historial_cat.setdefault(cat, []).append(float(g["monto"]))

    for p in presupuestos:
        cat = p["categoria"]
        limite = float(p["limite"])
        gastado = gasto_cat_mes.get(cat, 0.0)
        if limite <= 0:
            continue
        pct = (gastado / limite) * 100.0
        if pct >= 100.0 and prefs.get("alerta_100", 1):
            db.crear_alerta_si_nueva(
                id_usuario,
                "presupuesto",
                f"Presupuesto superado en {cat}",
                f"Llevas ${gastado:,.2f} de ${limite:,.2f} ({pct:.0f}%) en {mes}.",
                severidad="danger",
                referencia_clave=f"pres100_{p['id']}_{mes}",
            )
        elif pct >= 80.0 and prefs.get("alerta_80", 1):
            db.crear_alerta_si_nueva(
                id_usuario,
                "presupuesto",
                f"Cerca del límite en {cat}",
                f"Has consumido el {pct:.0f}% (${gastado:,.2f} de ${limite:,.2f}) este mes.",
                severidad="warning",
                referencia_clave=f"pres80_{p['id']}_{mes}",
            )

    if prefs.get("alerta_metas", 1):
        for m in db.listar_metas(id_usuario):
            obj = float(m.get("monto_objetivo") or 0.0)
            aho = float(m.get("monto_ahorrado") or 0.0)
            if obj > 0 and 0.85 * obj <= aho < obj:
                faltan = obj - aho
                db.crear_alerta_si_nueva(
                    id_usuario,
                    "meta",
                    f"Meta casi lograda: {m['nombre']}",
                    f"Llevas el {aho / obj * 100:.0f}%. Solo te faltan ${faltan:,.2f}.",
                    severidad="success",
                    referencia_clave=f"meta85_{m['id']}",
                )

    if prefs.get("alerta_inusual", 1) and gastos:
        ultimo = gastos[0]
        cat = ultimo["categoria"]
        montos = historial_cat.get(cat, [])
        if len(montos) >= 4:
            promedio = sum(montos[1:]) / len(montos[1:])
            if promedio > 0 and float(ultimo["monto"]) > promedio * 2.2:
                db.crear_alerta_si_nueva(
                    id_usuario,
                    "inusual",
                    f"Gasto inusual en {cat}",
                    f"'{ultimo['descripcion']}' (${ultimo['monto']:,.2f}) supera más del doble tu promedio (${promedio:,.2f}).",
                    severidad="warning",
                    referencia_clave=f"inusual_{ultimo['id']}",
                )


def proyectar_fin_de_mes(id_usuario):
    hoy = date.today()
    dias_mes = calendar.monthrange(hoy.year, hoy.month)[1]
    res = db.resumen_inicio(id_usuario)
    gastos_mes = res["gastos_mes"]
    if hoy.day <= 0:
        return {"gasto_actual": gastos_mes, "proyeccion_mes": gastos_mes, "promedio_diario": 0.0}
    promedio_diario = gastos_mes / hoy.day
    return {
        "gasto_actual": round(gastos_mes, 2),
        "proyeccion_mes": round(promedio_diario * dias_mes, 2),
        "promedio_diario": round(promedio_diario, 2),
    }


def _norm(texto):
    t = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _extraer_monto_objetivo(pregunta):
    """Detecta montos escritos en dígitos ('2000', '$2,000') o palabras ('dos mil')."""
    texto = _norm(pregunta).replace(",", "")
    coincidencias = re.findall(r"\b\d+(?:\.\d{1,2})?\b", texto)
    for c in coincidencias:
        val = float(c)
        if val >= 20:
            return val

    unidades = {
        "un": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
        "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
        "quince": 15, "veinte": 20, "treinta": 30, "cuarenta": 40, "cincuenta": 50,
    }
    centenas = {
        "cien": 100, "ciento": 100, "doscientos": 200, "trescientos": 300,
        "cuatrocientos": 400, "quinientos": 500, "seiscientos": 600,
        "setecientos": 700, "ochocientos": 800, "novecientos": 900,
    }
    tokens = re.findall(r"[a-z]+", texto)
    total = 0
    acum = 0
    encontrado = False
    for tok in tokens:
        if tok in unidades:
            acum += unidades[tok]
            encontrado = True
        elif tok in centenas:
            acum += centenas[tok]
            encontrado = True
        elif tok == "mil":
            total += (acum if acum > 0 else 1) * 1000
            acum = 0
            encontrado = True
    total += acum
    return float(total) if encontrado and total >= 20 else None


def _desglose_categorias_mes(id_usuario, mes):
    gastos = db.listar_gastos(id_usuario)
    por_cat = {}
    for g in gastos:
        if str(g["fecha"]).startswith(mes) and not g.get("ajeno_negocio"):
            por_cat[g["categoria"]] = por_cat.get(g["categoria"], 0.0) + float(g["monto"])
    return sorted(por_cat.items(), key=lambda x: x[1], reverse=True)


def _respuesta_local(id_usuario, pregunta, tipo_cuenta):
    res = db.resumen_inicio(id_usuario)
    proy = proyectar_fin_de_mes(id_usuario)
    metas = db.listar_metas(id_usuario)
    presupuestos = db.listar_presupuestos(id_usuario, mes=res["mes_actual"])
    desglose = _desglose_categorias_mes(id_usuario, res["mes_actual"])
    q = _norm(pregunta)

    gastos_mes = res["gastos_mes"]
    ingresos_mes = res["ingresos_mes"]
    balance = res["balance_mes"]
    top = res["top_categoria"]
    monto_objetivo = _extraer_monto_objetivo(pregunta)

    lineas = []
    if monto_objetivo:
        lineas.append(
            f"Para juntar **${monto_objetivo:,.2f}**, la cuota depende del plazo que elijas:"
        )
        lineas.append(
            f"- **En 6 meses:** aparta **${monto_objetivo / 6:,.2f} al mes** (~**${monto_objetivo / 26:,.2f} a la semana**).\n"
            f"- **En 1 año (12 meses):** serían **${monto_objetivo / 12:,.2f} al mes** (~**${monto_objetivo / 52:,.2f} a la semana**).\n"
            f"- **En 1 año y medio (18 meses):** bajaría a **${monto_objetivo / 18:,.2f} al mes** (~**${monto_objetivo / 78:,.2f} a la semana**).\n"
            f"- **En 2 años (24 meses):** serían **${monto_objetivo / 24:,.2f} al mes** (~**${monto_objetivo / 104:,.2f} a la semana**)."
        )
        etiqueta_ing = "ventas" if tipo_cuenta == "negocio" else "ingresos"
        if balance > 0:
            meses_reales = math.ceil(monto_objetivo / balance)
            lineas.append(
                f"Según tus datos reales en Pocket este mes ({etiqueta_ing} ${ingresos_mes:,.2f}, gastos ${gastos_mes:,.2f}), "
                f"tu balance libre es de **${balance:,.2f}/mes**. Si destinaras ese excedente completo, lo lograrías en unos **{meses_reales} meses**."
            )
        elif top:
            recorte = round(top["total"] * 0.15, 2)
            lineas.append(
                f"Este mes llevas gastos de **${gastos_mes:,.2f}** frente a **${ingresos_mes:,.2f}** de {etiqueta_ing}. "
                f"Tu mayor rubro es **{top['categoria']}** (${top['total']:,.2f}); recortando un 15% liberarías ~**${recorte:,.2f}/mes** para iniciar esa meta."
            )

    elif any(p in q for p in ("ahorr", "recort", "reduc", "consejo", "bajar")):
        if desglose:
            resumen_cats = ", ".join(f"{c} (${v:,.2f})" for c, v in desglose[:3])
            ahorro_15 = round(desglose[0][1] * 0.15, 2)
            lineas.append(f"Tus principales gastos este mes ({res['mes_actual']}) son: {resumen_cats}.")
            lineas.append(
                f"Si reduces un 15% **{desglose[0][0]}**, liberarías unos **${ahorro_15:,.2f} al mes** para tus metas o fondo de emergencia."
            )
        else:
            lineas.append("Aún no tienes gastos este mes; registra tus movimientos para detectar dónde recortar.")

    elif any(p in q for p in ("meta", "objetivo", "emergencia")):
        if metas:
            pend = [m for m in metas if m["monto_ahorrado"] < m["monto_objetivo"]]
            if pend:
                m = pend[0]
                faltan = m["monto_objetivo"] - m["monto_ahorrado"]
                lineas.append(
                    f"Tu meta activa prioritaria es **{m['nombre']}**: llevas **${m['monto_ahorrado']:,.2f}** "
                    f"de **${m['monto_objetivo']:,.2f}** (faltan **${faltan:,.2f}**)."
                )
            else:
                lineas.append("Ya completaste todas tus metas registradas. Puedes crear una nueva meta de respaldo.")
        else:
            lineas.append("No tienes metas creadas todavía. Te recomiendo iniciar un fondo de emergencia en la sección Metas.")

    elif any(p in q for p in ("proyecc", "cierre", "fin de mes", "presupuesto")):
        lineas.append(
            f"Al ritmo actual (**${proy['promedio_diario']:,.2f}/día**), cerrarías {res['mes_actual']} "
            f"gastando cerca de **${proy['proyeccion_mes']:,.2f}**."
        )
        if presupuestos:
            lineas.append(f"Tienes **{len(presupuestos)}** presupuesto(s) configurado(s) este mes.")

    else:
        etiqueta_ing = "ventas" if tipo_cuenta == "negocio" else "ingresos"
        lineas.append(
            f"Resumen real de **{res['mes_actual']}**: {etiqueta_ing} **${ingresos_mes:,.2f}**, "
            f"gastos **${gastos_mes:,.2f}**, balance neto **${balance:,.2f}**."
        )
        if top:
            lineas.append(f"Mayor categoría: **{top['categoria']}** (${top['total']:,.2f}).")
        lineas.append(f"Proyección de gasto al cierre del mes: **${proy['proyeccion_mes']:,.2f}**.")

    lineas.append("*Modo local offline (configura GEMINI_API_KEY para respuestas completas con Gemini).*")
    return "\n\n".join(lineas)


def responder_asistente(id_usuario, pregunta, tipo_cuenta="personal"):
    pregunta = (pregunta or "").strip()
    if not pregunta:
        return "Escribe una pregunta sobre tus finanzas.", "local"

    res = db.resumen_inicio(id_usuario)
    proy = proyectar_fin_de_mes(id_usuario)
    metas = db.listar_metas(id_usuario)
    presupuestos = db.listar_presupuestos(id_usuario, mes=res["mes_actual"])
    desglose = _desglose_categorias_mes(id_usuario, res["mes_actual"])
    recurrentes = db.listar_recurrentes(id_usuario, solo_activos=True)
    historial_chat = db.listar_chat(id_usuario)[-6:]

    clave = _clave_gemini()
    if clave:
        try:
            from google import genai

            extra_neg = ""
            if tipo_cuenta == "negocio":
                cobrar = sum(c["monto"] for c in db.listar_cuentas_cobrar(id_usuario) if not c["pagada"])
                pagar = sum(p["monto"] for p in db.listar_cuentas_pagar(id_usuario) if not p["pagada"])
                extra_neg = f"\nCuentas por cobrar (fiado): ${cobrar:.2f}. Cuentas por pagar: ${pagar:.2f}."

            contexto_txt = (
                f"Cuenta: {tipo_cuenta}. Moneda: USD (El Salvador). Mes actual: {res['mes_actual']}.\n"
                f"Ingresos/ventas mes: ${res['ingresos_mes']:.2f}. Gastos mes: ${res['gastos_mes']:.2f}. "
                f"Balance neto del mes: ${res['balance_mes']:.2f}. Proyección gasto cierre mes: ${proy['proyeccion_mes']:.2f}.\n"
                f"Desglose gastos del mes: {desglose[:8]}.\n"
                f"Pagos recurrentes activos: {[{'nombre': r['nombre'], 'monto': r['monto'], 'frecuencia': r['frecuencia']} for r in recurrentes[:6]]}.\n"
                f"Metas de ahorro: {[{'nombre': m['nombre'], 'ahorrado': m['monto_ahorrado'], 'objetivo': m['monto_objetivo'], 'limite': m.get('fecha_limite', '')} for m in metas[:6]]}.\n"
                f"Presupuestos del mes: {[{'categoria': p['categoria'], 'limite': p['limite']} for p in presupuestos[:8]]}.{extra_neg}"
            )

            conversacion = "\n".join(
                f"{'Usuario' if h['rol'] == 'usuario' else 'Asistente'}: {h['mensaje']}"
                for h in historial_chat
            )

            cliente = genai.Client(api_key=clave)
            prompt = (
                "Eres Gemini actuando como el asistente financiero personal de la app Pocket en El Salvador (moneda USD).\n"
                "Responde con la misma naturalidad, claridad, empatía y nivel práctico de Gemini: da plazos concretos "
                "(por ejemplo 6 meses, 1 año, 18 meses, 2 años con montos mensuales y semanales si preguntan por una compra o meta), "
                "considera costos reales del contexto salvadoreño (como traspaso, placas, casco o imprevistos si aplica) "
                "y conecta tus consejos con los números reales del usuario en Pocket cuando aporten valor, sin inventar cifras.\n"
                "Al final agrega una línea discreta indicando que es orientación educativa.\n\n"
                f"Datos reales del usuario en Pocket:\n{contexto_txt}\n\n"
                f"Conversación reciente:\n{conversacion}\n\n"
                f"Nueva pregunta del usuario: {pregunta}"
            )
            resp = cliente.models.generate_content(model="gemini-2.5-flash", contents=prompt)
            texto = (getattr(resp, "text", "") or "").strip()
            if texto:
                return texto, "gemini"
        except Exception:
            pass

    return _respuesta_local(id_usuario, pregunta, tipo_cuenta), "local"