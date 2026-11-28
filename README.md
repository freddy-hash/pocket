# Pocket

Aplicación web de finanzas personales con categorización inteligente de gastos.
Proyecto final de Programación Computacional III, Universidad Gerardo Barrios.

Equipo: Ledgerline
Coordinador: Freddy Isai Solis Gomez

## Integrantes

- Freddy Isai Solis Gomez
- Dixy Jimena Aamaya Romero
- Angely Gissel Rivera Sandoval
- Douglas Jefferson Sanchez Jurado

## Qué hace

Registra gastos en dólares y sugiere la categoría de cada gasto automáticamente con machine learning (TF-IDF y Naive Bayes, 90.58% de precisión). Además ofrece gráficos de gastos por categoría, presupuestos mensuales con alertas al 80% y 100%, metas de ahorro con abonos y progreso, y reportes mensuales descargables.

## Categorías de gasto

Comida y bebida, Transporte, Servicios básicos, Educación y materiales, Entretenimiento y salidas, Ropa y compras personales, Gastos médicos, Hogar renta y ahorro.

## Instalación

```
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Pruebas

```
python probar_db.py
```
## Documentación

- Manual de usuario: docs/manual_usuario.md
- Librerías usadas y por qué: docs/librerias.md
- Informe de diseño y pruebas: docs/informe_diseno_pruebas.md