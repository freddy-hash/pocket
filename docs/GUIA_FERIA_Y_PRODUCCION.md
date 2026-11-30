# Pocket — Guía de Feria, Plan B y Hoja de Ruta a Producción

## 1. Checklist del Día de la Feria
- [ ] Enlace de Streamlit Community Cloud abierto y probado en laptop y celular.
- [ ] Cuentas demo listas (`demo_personal` / `Pocket2026` y `demo_negocio` / `Tienda2026`).
- [ ] Probar flujo en vivo: Demo Personal -> Gasto con sugerencia -> Deshacer -> Presupuestos -> Metas -> Reporte PDF/Excel -> Asistente Gemini.
- [ ] Probar flujo Negocio: Ventas, Punto de equilibrio, Cuentas por cobrar (fiado) y Gasto ajeno al negocio.
- [ ] Batería cargada y terminal lista para Plan B offline.

## 2. Plan B Offline (si falla el Wi-Fi del evento)
Ejecuta en PowerShell dentro de la carpeta del proyecto:
```powershell
.\.venv\Scripts\Activate.ps1
streamlit run app.py