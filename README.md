# 🚲 EcoRuta
**Optimización geoespacial y predicción de demanda para la movilidad ciclista sustentable en Smart Cities (CDMX + ZMVM)**
Equipo 01 · TecNM Campus Tláhuac III · Proyecto Integrador (Fases 1–4)

Proyecto 100 % gratuito y de código abierto: GitHub + Streamlit Community Cloud + librerías libres de Python. Sin APIs de pago, sin credenciales y sin rastreadores.

## Inicio rápido
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.pipeline --force                         # Obtain → Scrub → Explore → Model
streamlit run dashboard/app.py
```
Si los archivos procesados no existen, el dashboard ejecuta el pipeline automáticamente en la primera carga (≈1 min).

## Estructura
```
data/raw/             CSV de entrada (con duplicados, nulos, atípicos y datos personales)
data/processed/       Datos limpios y agregados (sin datos personales)
src/                  config · generate_data · data_processing · eda · model · pipeline
dashboard/app.py      Dashboard Streamlit en modo oscuro
models/               Random Forest (.joblib) y métricas
.streamlit/config.toml  Tema oscuro y gatherUsageStats=false
```

## Bases de datos
Cinco fuentes de la Ciudad de México y la Zona Metropolitana del Valle de México (15 alcaldías y municipios), con la estructura de las fuentes abiertas de referencia. Los conjuntos incluidos son de **demostración (simulados)** y reproducibles (semilla fija, `src/generate_data.py`).

| Archivo | Contenido | Fuente abierta de referencia |
|---|---|---|
| `viajes_movilidad.csv` | Viajes de bicicleta compartida | Ecobici / ADIP · datos.cdmx.gob.mx |
| `siniestros_atus.csv` | Siniestros viales | INEGI-ATUS · inegi.org.mx |
| `clima_smn.csv` | Precipitación y temperatura horaria | SMN-CONAGUA · smn.conagua.gob.mx |
| `infraestructura_ciclista.csv` | Km de ciclovía y población por zona | Fuentes oficiales CDMX / Edomex / INEGI |
| `estaciones.csv` | Catálogo de estaciones con coordenadas | Ecobici / ADIP |

### Esquema de columnas
- `viajes_movilidad.csv`: `viaje_id, estacion_origen_id, fecha_hora_inicio, duracion_min` (+ `usuario_id, genero, edad`, eliminadas en el ETL)
- `clima_smn.csv`: `zona, fecha_hora, precipitacion_mm, temperatura_c`
- `siniestros_atus.csv`: `id_siniestro, fecha_hora, zona, lat, lon, interseccion, tipo_siniestro, gravedad` (+ datos del lesionado, eliminados en el ETL)
- `infraestructura_ciclista.csv`: `zona, ambito, tipo_zona, km_ciclovia, poblacion_miles`
- `estaciones.csv`: `estacion_id, nombre_estacion, zona, lat, lon, capacidad`

## Metodología OSEMN
| Etapa | Módulo | Descripción |
|---|---|---|
| **O**btain | `generate_data.py` | Carga de las 5 fuentes multi-fuente |
| **S**crub | `data_processing.py` | Elimina datos personales antes de guardar; duplicados; duraciones `<1` o `>120` min; centinelas y nulos climáticos (lluvia `0.0 mm`); coordenadas fuera de la ZMVM; rejilla estación×hora con ceros; índice de riesgo (siniestros ponderados a ≤1.5 km); Top 5 puntos rojos |
| **E**xplore | `eda.py` | Bimodalidad en días hábiles (≈08:00 y ≈18:00), perfil de fin de semana, efecto de la lluvia, sesgo central vs. periférica |
| **M**odel | `model.py` | `RandomForestRegressor(n_estimators=150, max_depth=12, random_state=42)`, división 80/20, guardado con `joblib` |
| i**N**terpret | `dashboard/app.py` | KPIs, mapa, simulador, importancia de variables y límites del modelo |

### Resultados (semilla 42)
- Eficiencia del ETL: **93.7 %** de registros retenidos (meta ≥ 90 %)
- Random Forest en prueba: **R² = 0.883 · RMSE = 3.15 · MAE = 2.16** viajes/hora
- Lluvia fuerte (>7.5 mm/h): ≈ −49 % de demanda frente a la misma estación y hora sin lluvia
- Cobertura: las zonas céntricas tienen ≈ 13× más km de ciclovía por habitante que las periféricas

## Despliegue gratuito
1. Sube el repositorio a GitHub (`data/raw/viajes_movilidad.csv` está en `.gitignore`; se regenera con el pipeline).
2. En [share.streamlit.io](https://share.streamlit.io) → *New app* → repositorio, rama `main`, archivo `dashboard/app.py`.
3. No requiere secretos ni variables de entorno.

## Declaración de privacidad y cumplimiento legal
**Alcance.** Herramienta educativa de analítica descriptiva sobre datos **agregados y anonimizados**. No recolecta ni muestra nombres, correos, identificadores personales ni trayectos individuales rastreables. Las columnas con datos personales se eliminan **antes** de guardar cualquier archivo procesado.

**Marco normativo.**
- Constitución Política de los Estados Unidos Mexicanos: Art. 6.º (acceso a la información pública) y Art. 16.º (protección de datos personales y derechos ARCO).
- Ley Federal de Protección de Datos Personales en Posesión de los Particulares (LFPDPPP) y normativa vigente: se aplican sus principios de licitud, finalidad, proporcionalidad y minimización.
- Lineamientos de transparencia y datos abiertos, con atribución de fuentes.
- UNESCO, Recomendación sobre la Ética de la Inteligencia Artificial (2021).
- AI Act de la Unión Europea (Reglamento 2024/1689): clasificación de **riesgo mínimo/nulo**, al tratarse de analítica descriptiva y agregada, sin perfilado individual ni decisiones automatizadas de alto riesgo.

**Sesgo geográfico y supervisión humana.** La cobertura de infraestructura y de datos no es uniforme en la ZMVM: una menor demanda en la periferia puede reflejar falta de infraestructura y no falta de necesidad. Los siniestros leves están subregistrados. El modelo usa datos históricos agregados y no predice eventos extraordinarios en tiempo real (manifestaciones, cierres viales). Los resultados apoyan, y no sustituyen, el criterio y la supervisión humana.

**Sin rastreadores ni costos.** Sin cookies de terceros ni analítica (`gatherUsageStats=false`); mapa con teselas abiertas.

## Créditos
Equipo 01, TecNM Campus Tláhuac III. Integrantes: _(completar)_ · Asesor/a: _(completar)_.
Construido con pandas, NumPy, scikit-learn, Plotly y Streamlit.
