import io
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from src.database import db
from src.ui import contexto


def _limpiar_latin1(texto):
    s = str(texto or "").replace("—", "-").replace("•", "-").replace("·", "-")
    return s.encode("latin-1", "replace").decode("latin-1")


def _generar_excel_bytes(df_resumen_gen, df_gastos, df_ingresos, df_pm):
    try:
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df_resumen_gen.to_excel(writer, sheet_name="Resumen", index=False)
            df_gastos.to_excel(writer, sheet_name="Gastos", index=False)
            df_ingresos.to_excel(writer, sheet_name="Ingresos", index=False)
            df_pm.to_excel(writer, sheet_name="Presupuestos y Metas", index=False)
        buffer.seek(0)
        return buffer.getvalue()
    except Exception:
        return None


def _generar_pdf_bytes(titulo_cuenta, periodo, total_ing, total_gas, df_cat, df_gastos):
    try:
        from fpdf import FPDF
    except ImportError:
        return None

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    # Encabezado Pocket azul marino y dorado
    pdf.set_fill_color(10, 26, 51)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_text_color(212, 175, 55)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_xy(14, 8)
    pdf.cell(0, 9, "Pocket - Reporte Financiero", ln=True)
    pdf.set_text_color(230, 236, 245)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_x(14)
    pdf.cell(0, 6, _limpiar_latin1(f"{titulo_cuenta} | Periodo: {periodo} | Moneda: USD"), ln=True)

    pdf.ln(10)
    pdf.set_text_color(10, 26, 51)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Resumen del periodo", ln=True)

    balance = total_ing - total_gas
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(62, 9, f"Ingresos: ${total_ing:,.2f}", border=1)
    pdf.cell(62, 9, f"Gastos: ${total_gas:,.2f}", border=1)
    pdf.cell(62, 9, f"Balance: ${balance:,.2f}", border=1, ln=True)

    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Gastos por categoria", ln=True)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(100, 8, "Categoria", border=1)
    pdf.cell(40, 8, "Cantidad", border=1)
    pdf.cell(46, 8, "Total (USD)", border=1, ln=True)

    pdf.set_font("Helvetica", "", 10)
    if df_cat.empty:
        pdf.cell(186, 8, "Sin gastos en el periodo.", border=1, ln=True)
    else:
        for _, row in df_cat.iterrows():
            pdf.cell(100, 7, _limpiar_latin1(row["Categoría"])[:45], border=1)
            pdf.cell(40, 7, str(int(row["Cantidad"])), border=1)
            pdf.cell(46, 7, f"${float(row['Total ($)']):,.2f}", border=1, ln=True)

    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Detalle reciente de movimientos (hasta 30)", ln=True)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(26, 7, "Fecha", border=1)
    pdf.cell(52, 7, "Categoria", border=1)
    pdf.cell(76, 7, "Descripcion", border=1)
    pdf.cell(32, 7, "Monto", border=1, ln=True)

    pdf.set_font("Helvetica", "", 9)
    if df_gastos.empty:
        pdf.cell(186, 7, "Sin movimientos registrados.", border=1, ln=True)
    else:
        for _, row in df_gastos.head(30).iterrows():
            pdf.cell(26, 7, str(row["Fecha"])[:10], border=1)
            pdf.cell(52, 7, _limpiar_latin1(row["Categoría"])[:24], border=1)
            pdf.cell(76, 7, _limpiar_latin1(row["Descripción"])[:36], border=1)
            pdf.cell(32, 7, f"${float(row['Monto ($)']):,.2f}", border=1, ln=True)

    salida = pdf.output()
    return bytes(salida) if not isinstance(salida, (bytes, bytearray)) else bytes(salida)


def mostrar_seccion_reportes(id_usuario: int):
    st.subheader("Reportes y exportación PDF / Excel")

    gastos = db.listar_gastos(id_usuario)
    ingresos = db.listar_ingresos(id_usuario)
    mes_actual = date.today().strftime("%Y-%m")

    modo_periodo = st.radio(
        "Modo de consulta",
        ["Por mes (AAAA-MM)", "Rango personalizado"],
        horizontal=True,
        key="rep_modo_periodo",
    )

    df_g = pd.DataFrame(gastos) if gastos else pd.DataFrame(columns=["fecha", "categoria", "descripcion", "monto"])
    df_i = pd.DataFrame(ingresos) if ingresos else pd.DataFrame(columns=["fecha", "categoria", "descripcion", "monto"])

    if not df_g.empty:
        df_g["fecha_str"] = df_g["fecha"].astype(str).str.slice(0, 10)
        df_g["monto"] = pd.to_numeric(df_g["monto"], errors="coerce").fillna(0.0)
    else:
        df_g["fecha_str"] = []

    if not df_i.empty:
        df_i["fecha_str"] = df_i["fecha"].astype(str).str.slice(0, 10)
        df_i["monto"] = pd.to_numeric(df_i["monto"], errors="coerce").fillna(0.0)
    else:
        df_i["fecha_str"] = []

    if modo_periodo == "Por mes (AAAA-MM)":
        meses_g = set(df_g["fecha_str"].str.slice(0, 7).tolist()) if not df_g.empty else set()
        meses_i = set(df_i["fecha_str"].str.slice(0, 7).tolist()) if not df_i.empty else set()
        meses = sorted(meses_g | meses_i | {mes_actual}, reverse=True)
        mes_sel = st.selectbox("Selecciona el mes", meses, index=meses.index(mes_actual))
        df_g_per = df_g[df_g["fecha_str"].str.startswith(mes_sel)].copy()
        df_i_per = df_i[df_i["fecha_str"].str.startswith(mes_sel)].copy()
        etiqueta_periodo = mes_sel
    else:
        c1, c2 = st.columns(2)
        desde = c1.date_input("Desde", value=date.today() - timedelta(days=30), key="rep_desde")
        hasta = c2.date_input("Hasta", value=date.today(), key="rep_hasta")
        d_iso, h_iso = desde.isoformat(), hasta.isoformat()
        df_g_per = df_g[(df_g["fecha_str"] >= d_iso) & (df_g["fecha_str"] <= h_iso)].copy()
        df_i_per = df_i[(df_i["fecha_str"] >= d_iso) & (df_i["fecha_str"] <= h_iso)].copy()
        etiqueta_periodo = f"{d_iso}_a_{h_iso}"

    total_gas = round(float(df_g_per["monto"].sum()), 2) if not df_g_per.empty else 0.0
    total_ing = round(float(df_i_per["monto"].sum()), 2) if not df_i_per.empty else 0.0
    balance = round(total_ing - total_gas, 2)

    m1, m2, m3 = st.columns(3)
    with m1:
        with st.container(border=True):
            st.metric("Ingresos del período", f"${total_ing:,.2f}")
    with m2:
        with st.container(border=True):
            st.metric("Gastos del período", f"${total_gas:,.2f}")
    with m3:
        with st.container(border=True):
            st.metric("Balance neto", f"${balance:,.2f}" if balance >= 0 else f"-${abs(balance):,.2f}")

    if not df_g_per.empty:
        resumen_cat = (
            df_g_per.groupby("categoria", as_index=False)
            .agg(Cantidad=("monto", "count"), Total=("monto", "sum"))
            .sort_values("Total", ascending=False)
        )
        resumen_cat["Total ($)"] = resumen_cat["Total"].round(2)
        resumen_cat["% del gasto"] = ((resumen_cat["Total ($)"] / total_gas) * 100.0).round(1) if total_gas > 0 else 0.0
        resumen_cat = resumen_cat.rename(columns={"categoria": "Categoría"})[["Categoría", "Cantidad", "Total ($)", "% del gasto"]]
    else:
        resumen_cat = pd.DataFrame(columns=["Categoría", "Cantidad", "Total ($)", "% del gasto"])

    df_g_det = (
        df_g_per[["fecha_str", "categoria", "descripcion", "monto"]]
        .sort_values("fecha_str", ascending=False)
        .rename(columns={"fecha_str": "Fecha", "categoria": "Categoría", "descripcion": "Descripción", "monto": "Monto ($)"})
        if not df_g_per.empty
        else pd.DataFrame(columns=["Fecha", "Categoría", "Descripción", "Monto ($)"])
    )

    df_i_det = (
        df_i_per[["fecha_str", "categoria", "descripcion", "monto"]]
        .sort_values("fecha_str", ascending=False)
        .rename(columns={"fecha_str": "Fecha", "categoria": "Categoría", "descripcion": "Descripción", "monto": "Monto ($)"})
        if not df_i_per.empty
        else pd.DataFrame(columns=["Fecha", "Categoría", "Descripción", "Monto ($)"])
    )

    st.markdown("### Resumen por categoría")
    if resumen_cat.empty:
        st.info("No hay gastos registrados en este período.")
    else:
        st.dataframe(resumen_cat, use_container_width=True, hide_index=True)

    st.markdown("### Detalle de movimientos")
    t_g, t_i = st.tabs(["Gastos", "Ingresos / Ventas"])
    with t_g:
        st.dataframe(df_g_det, use_container_width=True, hide_index=True)
    with t_i:
        st.dataframe(df_i_det, use_container_width=True, hide_index=True)

    # Preparar descargas: PDF, Excel 4 hojas y CSV
    titulo_cuenta = contexto.nombre_negocio() if contexto.es_negocio() else "Cuenta Personal"
    df_res_gen = pd.DataFrame(
        [
            {"Concepto": "Cuenta", "Valor": titulo_cuenta},
            {"Concepto": "Período", "Valor": etiqueta_periodo},
            {"Concepto": "Total Ingresos (USD)", "Valor": total_ing},
            {"Concepto": "Total Gastos (USD)", "Valor": total_gas},
            {"Concepto": "Balance Neto (USD)", "Valor": balance},
        ]
    )
    pres = db.listar_presupuestos(id_usuario, mes=mes_actual)
    metas = db.listar_metas(id_usuario)
    filas_pm = [{"Tipo": "Presupuesto", "Nombre": p["categoria"], "Objetivo/Límite": p["limite"], "Progreso": p["mes"]} for p in pres]
    filas_pm += [{"Tipo": "Meta", "Nombre": m["nombre"], "Objetivo/Límite": m["monto_objetivo"], "Progreso": m["monto_ahorrado"]} for m in metas]
    df_pm = pd.DataFrame(filas_pm) if filas_pm else pd.DataFrame(columns=["Tipo", "Nombre", "Objetivo/Límite", "Progreso"])

    csv_buf = io.StringIO()
    df_res_gen.to_csv(csv_buf, index=False)
    csv_buf.write("\nGASTOS\n")
    df_g_det.to_csv(csv_buf, index=False)
    csv_bytes = csv_buf.getvalue().encode("utf-8-sig")

    excel_bytes = _generar_excel_bytes(df_res_gen, df_g_det, df_i_det, df_pm)
    pdf_bytes = _generar_pdf_bytes(titulo_cuenta, etiqueta_periodo, total_ing, total_gas, resumen_cat, df_g_det)

    d1, d2, d3 = st.columns(3)
    with d1:
        if pdf_bytes:
            st.download_button(
                "Descargar PDF",
                data=pdf_bytes,
                file_name=f"pocket_reporte_{etiqueta_periodo}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )
        else:
            st.info("Instala `fpdf2` para generar PDF.")
    with d2:
        if excel_bytes:
            st.download_button(
                "Descargar Excel (4 hojas)",
                data=excel_bytes,
                file_name=f"pocket_reporte_{etiqueta_periodo}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        else:
            st.info("Instala `openpyxl` para generar Excel.")
    with d3:
        st.download_button(
            "Descargar CSV",
            data=csv_bytes,
            file_name=f"pocket_reporte_{etiqueta_periodo}.csv",
            mime="text/csv",
            use_container_width=True,
        )