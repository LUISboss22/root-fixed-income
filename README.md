# Dashboard de Renta Fija: CETES y Bonos M

Dashboard interactivo en Streamlit para construir la curva cupón cero (bootstrapping + interpolación), valuar CETES y Bonos M, y estresar un portafolio.

![Dashboard](screenshots/dashboard.png)

## Funcionalidades
- Curva cupón cero (interpolación lineal, spline cúbica y log-linear)
- Precios limpios/sucios y YTM
- Duración, convexidad y DV01
- Escenarios de shock en puntos base
- Calculadora individual precio ↔ tasa

## Instalación
```
pip install -r requirements.txt
streamlit run app.py
```

## Tecnologías
Python, Streamlit, Pandas, NumPy, SciPy, Plotly

*Los datos de mercado incluidos son de ejemplo.*

## Autor
Luis Fernando Reyes | [LinkedIn](https://www.linkedin.com/in/luis-fernando-r-rmz12)