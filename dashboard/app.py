"""EcoRuta · Dashboard Streamlit (modo oscuro moderno).  Ejecutar:  streamlit run dashboard/app.py"""
import json
import sys
from pathlib import Path

_aqui = Path(__file__).resolve()
ROOT = next((p for p in [_aqui.parent, *_aqui.parents] if (p / "src" / "config.py").exists()), _aqui.parents[1])
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import eda, model, pipeline
from src.config import FRANJAS, NIVELES_RIESGO, PROCESSED, ZONA_NOMBRES

st.set_page_config(page_title="EcoRuta · Movilidad ciclista ZMVM", page_icon="🚲", layout="wide")

LIMA, NARANJA, AZUL, ROJO, AMARILLO = "#C6F432", "#FF7A3D", "#7DD3FC", "#FF4D6D", "#FFD84D"

CSS = """
<style>
:root{--lima:#C6F432;--naranja:#FF7A3D;--azul:#7DD3FC;--card:rgba(255,255,255,.045);--borde:rgba(255,255,255,.09);--txt:#EEF2F6;--mut:#8F9BAD;}
.stApp{background:radial-gradient(1100px 520px at 88% -8%,rgba(198,244,50,.10),transparent 60%),radial-gradient(900px 480px at -8% 6%,rgba(125,211,252,.08),transparent 55%),#0A0C10;}
header[data-testid="stHeader"]{background:transparent;}
#MainMenu,footer{visibility:hidden;}
.block-container{padding-top:1.4rem;max-width:1400px;}
h1,h2,h3{letter-spacing:-.02em;}

/* Tarjetas de cristal */
[data-testid="stPlotlyChart"],[data-testid="stDataFrame"],[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stExpander"],[data-testid="stAlert"]{
  background:var(--card);border:1px solid var(--borde)!important;border-radius:22px;backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);box-shadow:0 10px 30px rgba(0,0,0,.28);}
[data-testid="stPlotlyChart"]{padding:8px 6px 2px;overflow:hidden;}
[data-testid="stExpander"] details{border:none!important;}

/* Encabezado */
.hero{padding:6px 0 18px;}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px;}
.badge{border:1px solid var(--borde);background:var(--card);padding:5px 12px;border-radius:999px;font-size:.78rem;color:var(--mut);}
.badge.on{color:var(--lima);border-color:rgba(198,244,50,.4);}
.hero h1{font-size:clamp(2rem,4.6vw,3.5rem);line-height:1.05;letter-spacing:-.03em;margin:0;font-weight:700;padding:0;}
.grad{background:linear-gradient(90deg,#F4E3B1,#FF9A4D 70%,#FF7A3D);-webkit-background-clip:text;background-clip:text;color:transparent;}
.hero p{color:var(--mut);margin:10px 0 0;max-width:780px;}

/* KPIs */
.kpi-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin:6px 0 18px;}
.kpi{position:relative;background:var(--card);border:1px solid var(--borde);border-radius:22px;padding:16px 18px;backdrop-filter:blur(14px);overflow:hidden;}
.kpi-l{color:var(--mut);font-size:.72rem;text-transform:uppercase;letter-spacing:.09em;font-weight:600;}
.kpi-v{font-size:1.9rem;font-weight:700;letter-spacing:-.02em;margin-top:6px;line-height:1.1;}
.kpi-s{color:var(--mut);font-size:.8rem;margin-top:4px;}
.kpi.hot{background:linear-gradient(135deg,#FF8A3D,#FF5E3A);border:none;color:#1A0F08;}
.kpi.hot .kpi-l,.kpi.hot .kpi-s{color:rgba(26,15,8,.74);}
.kpi.lima{background:linear-gradient(135deg,#D6FF4A,#B6EA1F);border:none;color:#0E1403;}
.kpi.lima .kpi-l,.kpi.lima .kpi-s{color:rgba(14,20,3,.72);}
.spark{position:absolute;right:12px;bottom:12px;width:46%;height:34px;opacity:.85;}

/* Notas */
.insight,.aviso{border-left:3px solid var(--lima);background:var(--card);padding:12px 16px;border-radius:14px;color:#D6DEE9;font-size:.92rem;margin:8px 0;}
.aviso{border-left-color:var(--naranja);}
.sec{font-size:1.05rem;font-weight:650;margin:20px 0 8px;}

/* Pestañas tipo píldora */
.stTabs [data-baseweb="tab-list"]{gap:6px;background:var(--card);border:1px solid var(--borde);padding:6px;border-radius:999px;width:fit-content;max-width:100%;overflow-x:auto;}
.stTabs [data-baseweb="tab"]{height:40px;padding:0 20px;border-radius:999px;background:transparent;}
.stTabs [data-baseweb="tab"] p{color:var(--mut);font-weight:600;}
.stTabs [aria-selected="true"]{background:var(--lima)!important;}
.stTabs [aria-selected="true"] p{color:#0A0C10!important;}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"]{display:none;}

/* Controles */
[data-testid="stWidgetLabel"] p{color:var(--mut);font-size:.74rem;text-transform:uppercase;letter-spacing:.08em;font-weight:600;}
button[data-testid^="stBaseButton-pills"],button[data-testid^="stBaseButton-segmented_control"]{
  border-radius:999px!important;background:rgba(255,255,255,.05)!important;border:1px solid var(--borde)!important;color:var(--txt)!important;padding:.2rem .85rem;transition:.15s;}
button[data-testid^="stBaseButton-pills"]:hover,button[data-testid^="stBaseButton-segmented_control"]:hover{border-color:rgba(198,244,50,.5)!important;}
button[data-testid="stBaseButton-pillsActive"],button[data-testid="stBaseButton-segmented_controlActive"]{
  background:var(--lima)!important;border-color:var(--lima)!important;box-shadow:0 0 18px rgba(198,244,50,.28);}
button[data-testid="stBaseButton-pillsActive"] p,button[data-testid="stBaseButton-segmented_controlActive"] p{color:#0A0C10!important;font-weight:700;}
span[data-baseweb="tag"]{background:rgba(198,244,50,.14)!important;border:1px solid rgba(198,244,50,.35);border-radius:999px!important;}
span[data-baseweb="tag"],span[data-baseweb="tag"] span{color:var(--lima)!important;}
div[data-baseweb="select"]>div,div[data-baseweb="input"]>div{background:rgba(255,255,255,.05)!important;border:1px solid var(--borde)!important;border-radius:14px!important;}
div[role="slider"]{background:var(--lima)!important;box-shadow:0 0 0 4px rgba(198,244,50,.18),0 0 16px rgba(198,244,50,.5)!important;}
[data-testid="stSliderThumbValue"]{color:var(--lima)!important;font-weight:700;}

/* Barra lateral */
section[data-testid="stSidebar"]{background:rgba(14,17,23,.82);border-right:1px solid var(--borde);backdrop-filter:blur(16px);}
.brand{display:flex;gap:12px;align-items:center;margin:4px 0 18px;}
.brand-ico{width:44px;height:44px;border-radius:14px;background:var(--lima);display:grid;place-items:center;font-size:1.4rem;box-shadow:0 0 24px rgba(198,244,50,.35);}
.brand b{font-size:1.15rem;display:block;}
.brand small{color:var(--mut);}
.side-foot{color:var(--mut);font-size:.75rem;margin-top:14px;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------- utilidades ----------
def _plot(fig, height=360):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=height,
                      margin=dict(l=16, r=16, t=56, b=16), font=dict(color="#C9D1D9"),
                      title=dict(font=dict(size=15, color="#F2F5F8"), x=0.02), legend=dict(orientation="h", y=-0.18, x=0),
                      hoverlabel=dict(bgcolor="#151922", bordercolor="#2A3140"))
    fig.update_xaxes(gridcolor="rgba(255,255,255,.05)", zeroline=False, linecolor="rgba(255,255,255,.08)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,.05)", zeroline=False)
    try:
        fig.update_traces(marker_cornerradius=8, selector=dict(type="bar"))
    except Exception:
        pass
    _mostrar(fig)


def _mostrar(fig):
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:
        st.plotly_chart(fig, use_container_width=True)


def _tabla(df):
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True)


def _pills(label, opciones, default=None, multi=True, key=None, on_change=None, vacio_es_todo=True):
    """Botones tipo píldora (st.pills); si la versión de Streamlit no los tiene, usa multiselect/radio."""
    if hasattr(st, "pills"):
        sel = st.pills(label, opciones, selection_mode="multi" if multi else "single", default=default, key=key, on_change=on_change)
    elif multi:
        sel = st.multiselect(label, opciones, default=default or [], key=key)
    else:
        sel = st.radio(label, opciones, horizontal=True, key=key)
    if multi:
        sel = list(sel or [])
        return sel if (sel or not vacio_es_todo) else list(opciones)
    return sel


def _kpi(label, valor, sub="", variante="", spark=""):
    return f'<div class="kpi {variante}"><div class="kpi-l">{label}</div><div class="kpi-v">{valor}</div><div class="kpi-s">{sub}</div>{spark}</div>'


def _kpis(items):
    st.markdown('<div class="kpi-grid">' + "".join(items) + "</div>", unsafe_allow_html=True)


def _spark(vals, w=120, h=34):
    v = np.asarray(vals, dtype=float)
    if len(v) < 2 or v.max() == v.min():
        return ""
    x = np.linspace(2, w - 2, len(v))
    y = h - 3 - (v - v.min()) / (v.max() - v.min()) * (h - 8)
    pts = " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(x, y))
    return (f'<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none"><polyline points="{pts}" fill="none" '
            f'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


# ---------- carga de datos (si faltan artefactos, se generan solos) ----------
if not pipeline.artefactos_listos():
    with st.spinner("Primera ejecución: preparando datos y entrenando el modelo (≈1 min)…"):
        pipeline.run_all(verbose=False)


@st.cache_data(show_spinner=False)
def cargar():
    dem = pd.read_csv(PROCESSED / "demanda_horaria.csv", parse_dates=["fecha_hora"])
    sin = pd.read_csv(PROCESSED / "siniestros_limpios.csv", parse_dates=["fecha_hora"])
    return (dem, sin, pd.read_csv(PROCESSED / "estaciones.csv"), pd.read_csv(PROCESSED / "puntos_criticos.csv"),
            pd.read_csv(PROCESSED / "infraestructura.csv"), json.loads((PROCESSED / "metricas_etl.json").read_text(encoding="utf-8")))


@st.cache_resource(show_spinner=False)
def cargar_modelo():
    return model.cargar_modelo()


dem, sin, est, pcrit, infra, m_etl = cargar()
bundle = cargar_modelo()
met = bundle["metricas"]

# ---------- barra lateral: filtros ----------
with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-ico">🚲</div><div><b>EcoRuta</b><small>Movilidad ciclista · ZMVM</small></div></div>',
                unsafe_allow_html=True)
    tipos = _pills("Tipo de zona", ["Central", "Periférica"], default=["Central", "Periférica"], key="f_tipo")
    zonas_disp = [z for z in ZONA_NOMBRES if z in set(est.loc[est["tipo_zona"].isin(tipos), "zona"])]
    zonas_sel = st.multiselect("Alcaldía / Municipio", zonas_disp, placeholder="Todas las zonas")
    zonas = zonas_sel or zonas_disp
    franjas = _pills("Franja horaria", FRANJAS, default=FRANJAS, key="f_franja")
    riesgos = _pills("Nivel de riesgo", NIVELES_RIESGO, default=NIVELES_RIESGO, key="f_riesgo")
    st.markdown('<div class="side-foot">Sin selección = se muestra todo.<br>Datos agregados y anónimos · sin rastreadores · código abierto.</div>',
                unsafe_allow_html=True)

f_est = est[est["zona"].isin(zonas) & est["nivel_riesgo"].isin(riesgos)]
d = dem[dem["estacion_id"].isin(f_est["estacion_id"]) & dem["franja"].isin(franjas)]
s = sin[sin["zona"].isin(zonas) & sin["franja"].isin(franjas)]

# ---------- encabezado ----------
st.markdown("""
<div class="hero">
  <div class="badges"><span class="badge on">Equipo 01 · TecNM Campus Tláhuac III</span><span class="badge">CDMX + ZMVM</span>
  <span class="badge">Datos agregados · sin datos personales</span><span class="badge">Conjunto de demostración (simulado)</span></div>
  <h1>EcoRuta · <span class="grad">movilidad ciclista inteligente</span></h1>
  <p>Optimización geoespacial y predicción de demanda para una movilidad ciclista sustentable en Smart Cities.</p>
</div>""", unsafe_allow_html=True)

if d.empty:
    st.warning("Los filtros actuales no dejan datos. Amplía la selección en la barra lateral.")
    st.stop()

perfil = eda.perfil_horario(d)
base_spark = perfil[perfil["tipo_dia"] == "Hábil"].sort_values("hora")["viajes_hora"] if not perfil.empty else []
_kpis([
    _kpi("Viajes en el periodo", f"{int(d['demanda_hora'].sum()):,}", f"{d['fecha'].nunique()} días · {f_est['estacion_id'].nunique()} estaciones", "hot", _spark(base_spark)),
    _kpi("Viajes por hora", f"{d.groupby('fecha_hora')['demanda_hora'].sum().mean():.1f}", "promedio con los filtros"),
    _kpi("Zonas", f"{d['zona'].nunique()}", "alcaldías y municipios"),
    _kpi("Siniestros", f"{len(s):,}", "registros limpios"),
    _kpi("Eficiencia ETL", f"{m_etl['eficiencia_procesamiento_pct']:.1f}%", "meta ≥ 90 %"),
    _kpi("R² del modelo", f"{met['r2']:.3f}", "prueba (20 %)", "lima"),
])

tab1, tab2, tab3, tab4 = st.tabs(["Panorama", "Mapa", "Simulador", "Datos y legal"])

# ================= TAB 1 =================
with tab1:
    c1, c2 = st.columns([3, 2])
    with c1:
        fig = go.Figure()
        for td, col, rel in [("Hábil", LIMA, "rgba(198,244,50,.13)"), ("Fin de semana", AZUL, "rgba(125,211,252,.10)")]:
            x = perfil[perfil["tipo_dia"] == td]
            fig.add_trace(go.Scatter(x=x["hora"], y=x["viajes_hora"], name=td, mode="lines", line=dict(color=col, width=3, shape="spline"),
                                     fill="tozeroy", fillcolor=rel, hovertemplate="%{x}:00 · %{y:.1f} viajes<extra>" + td + "</extra>"))
        fig.add_vrect(x0=7, x1=9, fillcolor=LIMA, opacity=0.07, line_width=0)
        fig.add_vrect(x0=17, x1=19, fillcolor=LIMA, opacity=0.07, line_width=0)
        fig.update_layout(title="Demanda horaria · hábil vs. fin de semana", xaxis_title="Hora del día", yaxis_title="Viajes por hora")
        fig.update_xaxes(dtick=2)
        _plot(fig, 380)
    with c2:
        ll = eda.efecto_lluvia(d)
        fig = px.bar(ll, x="categoria", y="cambio_pct", color="cambio_pct", color_continuous_scale=["#FF5E3A", "#FFB84D", LIMA],
                     labels={"categoria": "", "cambio_pct": "Cambio en demanda (%)"}, title="Impacto de la lluvia en la demanda")
        fig.update_coloraxes(showscale=False)
        _plot(fig, 380)
    picos = eda.detectar_picos(perfil)
    if "habil" in picos:
        a = picos["habil"]
        msg = (f"Patrón <b>bimodal</b> en días hábiles: pico matutino a las {a['pico_matutino']:02d}:00 y vespertino a las "
               f"{a['pico_vespertino']:02d}:00 (viaje pendular casa–trabajo/escuela)." if a["bimodal"]
               else "Con los filtros actuales no se aprecia un patrón bimodal claro.")
        if "fin_semana" in picos and picos["fin_semana"]["unimodal_mediodia"]:
            msg += f" En fin de semana domina una sola campana de mediodía (pico {picos['fin_semana']['pico']:02d}:00), de uso recreativo."
        fuerte = ll[ll["categoria"].astype(str).str.startswith("Fuerte")]
        if not fuerte.empty:
            msg += f" Con lluvia fuerte la demanda cae ≈ {abs(fuerte['cambio_pct'].iloc[0]):.0f}% frente a la misma estación y hora sin lluvia."
        st.markdown(f'<div class="insight">{msg}</div>', unsafe_allow_html=True)

    c3, c4 = st.columns(2)
    with c3:
        top = (d.groupby(["nombre_estacion", "tipo_zona"], as_index=False)["demanda_hora"].sum().nlargest(10, "demanda_hora").sort_values("demanda_hora"))
        fig = px.bar(top, x="demanda_hora", y="nombre_estacion", orientation="h", color="tipo_zona",
                     color_discrete_map={"Central": LIMA, "Periférica": NARANJA},
                     labels={"demanda_hora": "Viajes", "nombre_estacion": "", "tipo_zona": ""}, title="Top 10 estaciones de mayor flujo")
        _plot(fig, 400)
    with c4:
        z = d.groupby("zona", as_index=False)["demanda_hora"].sum().sort_values("demanda_hora", ascending=False)
        fig = px.bar(z, x="zona", y="demanda_hora", labels={"zona": "", "demanda_hora": "Viajes"}, title="Viajes por zona",
                     color_discrete_sequence=[LIMA])
        _plot(fig, 400)

# ================= TAB 2 =================
with tab2:
    capas = _pills("Capas del mapa", ["Estaciones", "Siniestros", "Puntos rojos", "Ciclovías"],
                   default=["Estaciones", "Siniestros", "Puntos rojos", "Ciclovías"], key="f_capas", vacio_es_todo=False)
    fig = go.Figure()
    if "Ciclovías" in capas:
        cent = pd.DataFrame([{"zona": z_, "lat": g["lat"].mean(), "lon": g["lon"].mean()} for z_, g in est.groupby("zona")])
        zi = infra[infra["zona"].isin(zonas)].merge(cent, on="zona")
        fig.add_trace(go.Scattermap(lat=zi["lat"], lon=zi["lon"], mode="markers", name="Km de ciclovía (por zona)",
                                    marker=dict(size=np.clip(zi["km_ciclovia"] * 0.9 + 14, 14, 70), color=AZUL, opacity=0.25),
                                    text=zi["zona"] + ": " + zi["km_ciclovia"].astype(str) + " km", hoverinfo="text"))
    if "Siniestros" in capas:
        for g, col in [("Leve", AMARILLO), ("Grave", NARANJA), ("Fatal", ROJO), ("No especificada", "#94A3B8")]:
            x = s[s["gravedad"] == g]
            if len(x):
                fig.add_trace(go.Scattermap(lat=x["lat"], lon=x["lon"], mode="markers", name=f"Siniestro {g.lower()}",
                                            marker=dict(size=6, color=col, opacity=0.65), text=x["tipo_siniestro"] + " · " + x["zona"], hoverinfo="text"))
    if "Estaciones" in capas:
        e = f_est.copy()
        e["demanda_total"] = e["estacion_id"].map(d.groupby("estacion_id")["demanda_hora"].sum()).fillna(0)
        fig.add_trace(go.Scattermap(lat=e["lat"], lon=e["lon"], mode="markers", name="Estaciones",
                                    marker=dict(size=np.clip(e["demanda_total"] / max(e["demanda_total"].max(), 1) * 20 + 8, 8, 28), color=LIMA, opacity=0.92),
                                    text=e["nombre_estacion"] + "<br>Viajes: " + e["demanda_total"].astype(int).astype(str) + "<br>Riesgo: " + e["nivel_riesgo"],
                                    hoverinfo="text"))
    if "Puntos rojos" in capas:
        p = pcrit.head(5)
        fig.add_trace(go.Scattermap(lat=p["lat"], lon=p["lon"], mode="markers+text", name="Puntos rojos", marker=dict(size=22, color=ROJO),
                                    text=["#" + str(i) for i in p["rank"]], textfont=dict(color="white", size=12),
                                    hovertext=p["interseccion"] + "<br>Score: " + p["score_riesgo"].astype(int).astype(str), hoverinfo="text"))
    fig.update_layout(map=dict(style="carto-darkmatter", center=dict(lat=19.43, lon=-99.10), zoom=9.2), height=600,
                      margin=dict(l=0, r=0, t=0, b=0), template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=0.01, bgcolor="rgba(10,12,16,.7)"))
    _mostrar(fig)

    c1, c2 = st.columns([2, 3])
    with c1:
        st.markdown('<div class="sec">Top 5 puntos rojos</div>', unsafe_allow_html=True)
        t5 = pcrit.head(5)[["rank", "interseccion", "siniestros", "fatales", "score_riesgo"]].rename(
            columns={"rank": "#", "interseccion": "Intersección", "siniestros": "Siniestros", "fatales": "Fatales", "score_riesgo": "Score"})
        _tabla(t5)
        st.caption("Score = siniestros ponderados por gravedad (leve 1 · grave 3 · fatal 5).")
    with c2:
        t, zt = eda.sesgo_territorial(dem, infra, sin, est)
        fig = px.bar(t.melt(id_vars="tipo_zona", value_vars=["km_ciclovia_por_100k_hab", "estaciones_por_100k_hab", "siniestros_por_100k_hab"]),
                     x="variable", y="value", color="tipo_zona", barmode="group", color_discrete_map={"Central": LIMA, "Periférica": NARANJA},
                     labels={"variable": "", "value": "Valor por 100 mil hab.", "tipo_zona": ""}, title="Sesgo territorial: central vs. periférica")
        fig.update_xaxes(ticktext=["Km de ciclovía", "Estaciones", "Siniestros"],
                         tickvals=["km_ciclovia_por_100k_hab", "estaciones_por_100k_hab", "siniestros_por_100k_hab"])
        _plot(fig, 330)
    r = t.set_index("tipo_zona")
    if {"Central", "Periférica"} <= set(r.index):
        razon = r.loc["Central", "km_ciclovia_por_100k_hab"] / max(r.loc["Periférica", "km_ciclovia_por_100k_hab"], 0.01)
        st.markdown(f'<div class="aviso"><b>Sesgo de cobertura:</b> las zonas céntricas tienen ≈ {razon:.0f}× más km de ciclovía por habitante que las '
                    f'periféricas. Una menor demanda en la periferia puede reflejar falta de infraestructura y de datos, no falta de necesidad.</div>',
                    unsafe_allow_html=True)

# ================= TAB 3 =================
LLUVIA_PRESETS = {"☀️ Seca": 0.0, "🌦️ Ligera": 1.5, "🌧️ Moderada": 5.0, "⛈️ Fuerte": 12.0, "🌩️ Tormenta": 25.0}


def _aplicar_preset():
    v = st.session_state.get("lluvia_preset")
    if v:
        st.session_state["lluvia"] = LLUVIA_PRESETS[v]


with tab3:
    st.markdown('<div class="sec">Simulador de demanda horaria · Random Forest</div>', unsafe_allow_html=True)
    c1, c2 = st.columns([1, 2])
    with c1:
        with st.container(border=True):
            zona_s = st.selectbox("Zona / Alcaldía / Municipio", ZONA_NOMBRES, index=0)
            est_z = est[est["zona"] == zona_s]
            nom = st.selectbox("Estación", est_z["nombre_estacion"].tolist())
            if hasattr(st, "segmented_control"):
                tipo_dia = st.segmented_control("Tipo de día", ["Hábil", "Fin de semana"], default="Hábil", key="tipo_dia") or "Hábil"
            else:
                tipo_dia = st.radio("Tipo de día", ["Hábil", "Fin de semana"], horizontal=True)
            _pills("Condición de lluvia", list(LLUVIA_PRESETS), multi=False, key="lluvia_preset", on_change=_aplicar_preset)
            st.session_state.setdefault("lluvia", 0.0)
            lluvia = st.slider("Precipitación fina", 0.0, 30.0, step=0.5, key="lluvia", format="%.1f mm/h")
            ventana = st.slider("Horas con lluvia", 0, 23, (14, 20), format="%d:00")
            temp = st.slider("Temperatura", 8, 35, 20, format="%d °C")
    fila = est_z[est_z["nombre_estacion"] == nom].iloc[0].to_dict()
    es_fin = tipo_dia == "Fin de semana"
    con = model.predecir_dia(bundle, fila, es_fin, lluvia, temp, ventana)
    sinl = model.predecir_dia(bundle, fila, es_fin, 0.0, temp, ventana)
    with c2:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=sinl["hora"], y=sinl["demanda_estimada"], name="Sin lluvia", line=dict(color="#64748B", dash="dot", shape="spline")))
        fig.add_trace(go.Scatter(x=con["hora"], y=con["demanda_estimada"], name=f"Con {lluvia:.1f} mm/h", line=dict(color=LIMA, width=3.5, shape="spline"),
                                 fill="tonexty", fillcolor="rgba(198,244,50,.12)"))
        if lluvia > 0:
            fig.add_vrect(x0=ventana[0], x1=ventana[1], fillcolor=AZUL, opacity=0.08, line_width=0)
        fig.update_layout(title=f"Proyección de viajes por hora · {nom}", xaxis_title="Hora del día", yaxis_title="Viajes estimados")
        fig.update_xaxes(dtick=2)
        _plot(fig, 400)
    tot, tot0 = con["demanda_estimada"].sum(), sinl["demanda_estimada"].sum()
    pico = con.loc[con["demanda_estimada"].idxmax()]
    delta = f"{(tot / tot0 - 1) * 100:+.1f}% vs. sin lluvia" if tot0 else ""
    _kpis([
        _kpi("Viajes estimados / día", f"{tot:.0f}", delta, "hot", _spark(con["demanda_estimada"])),
        _kpi("Hora pico", f"{int(pico['hora']):02d}:00", "mayor demanda del día"),
        _kpi("Viajes en hora pico", f"{pico['demanda_estimada']:.1f}", "estimado"),
        _kpi("Riesgo de la estación", f"{fila['nivel_riesgo']}", f"índice {fila['indice_riesgo']:.0f}/100"),
    ])

    st.markdown('<div class="sec">Desempeño del modelo (20 % de prueba)</div>', unsafe_allow_html=True)
    _kpis([_kpi("R²", f"{met['r2']:.3f}", "varianza explicada", "lima"), _kpi("RMSE", f"{met['rmse']:.2f}", "viajes por hora"),
           _kpi("MAE", f"{met['mae']:.2f}", "viajes por hora")])
    imp = bundle["importancias"].sort_values("importancia")
    fig = px.bar(imp, x="importancia", y="variable", orientation="h", color_discrete_sequence=[LIMA], title="Importancia de variables",
                 labels={"importancia": "Importancia", "variable": ""})
    _plot(fig, 420)
    st.markdown(f'<div class="aviso"><b>Límites del modelo.</b> {model.ADVERTENCIA} Random Forest (150 árboles, profundidad 12, '
                f'división 80/20, semilla 42). Las métricas corresponden al conjunto de demostración.</div>', unsafe_allow_html=True)

# ================= TAB 4 =================
with tab4:
    st.markdown('<div class="sec">Instrucciones de uso</div>', unsafe_allow_html=True)
    st.markdown("1. Ajusta los **filtros laterales** (tipo de zona, alcaldía, franja y riesgo). 2. Explora **Panorama** y **Mapa**. "
                "3. En **Simulador**, elige estación, tipo de día y condición de lluvia para ver la proyección.")
    st.markdown('<div class="sec">Bases de datos</div>', unsafe_allow_html=True)
    _tabla(pd.DataFrame([
        ["viajes_movilidad.csv", "Viajes de bicicleta compartida (tipo Ecobici/ADIP)", "datos.cdmx.gob.mx"],
        ["siniestros_atus.csv", "Siniestros viales (tipo INEGI-ATUS)", "inegi.org.mx"],
        ["clima_smn.csv", "Precipitación y temperatura horaria (tipo SMN/CONAGUA)", "smn.conagua.gob.mx"],
        ["infraestructura_ciclista.csv", "Km de ciclovía y población por zona", "Fuentes oficiales CDMX/Edomex/INEGI"],
        ["estaciones.csv", "Catálogo de estaciones con coordenadas", "Ecobici/ADIP"]], columns=["Archivo", "Contenido", "Fuente abierta de referencia"]))
    st.caption("Conjunto de demostración (simulado) con la estructura de las fuentes indicadas.")
    st.markdown("**Resultado del ETL:** " + f"{m_etl['viajes_filas_raw']:,} registros crudos → {m_etl['viajes_filas_limpias']:,} limpios "
                f"({m_etl['eficiencia_procesamiento_pct']}%); duplicados eliminados: {m_etl['viajes_duplicados_eliminados']:,}; "
                f"duraciones fuera de 1–120 min o nulas: {m_etl['viajes_duracion_invalida_eliminados']:,}; "
                f"datos personales eliminados: {', '.join(m_etl['viajes_columnas_pii_eliminadas'] + m_etl['siniestros_columnas_pii_eliminadas'])}.")

    with st.expander("🔒 Declaración de privacidad y cumplimiento legal", expanded=True):
        st.markdown("""
**Alcance.** EcoRuta es una herramienta **educativa y de analítica descriptiva** sobre datos **agregados y anonimizados**. No recolecta, almacena ni muestra nombres, correos, identificadores personales ni trayectos individuales rastreables. Las columnas con datos personales (identificador de usuario, género, edad, nombre/edad/sexo de lesionados) se **eliminan en el ETL antes de guardar** cualquier archivo procesado.

**Marco normativo (referencia).**
- **Constitución Política de los Estados Unidos Mexicanos:** Art. 6.º (acceso a la información pública y a datos abiertos) y Art. 16.º, segundo párrafo (protección de datos personales y derechos **ARCO**: acceso, rectificación, cancelación y oposición).
- **LFPDPPP** (Ley Federal de Protección de Datos Personales en Posesión de los Particulares) y su normativa vigente: al no tratarse datos personales, el proyecto aplica de todos modos sus principios de licitud, finalidad, proporcionalidad y minimización.
- **Transparencia y datos abiertos:** uso exclusivo de fuentes públicas con atribución.
- **UNESCO – Recomendación sobre la Ética de la IA (2021):** proporcionalidad, no dañar, equidad, transparencia y supervisión humana.
- **AI Act (UE, Reglamento 2024/1689):** autoevaluación de **riesgo mínimo/nulo**: analítica agregada, sin perfilado individual, sin identificación biométrica y sin decisiones automatizadas de alto riesgo.

**Derechos ARCO.** Al no existir datos personales, no hay titulares a quienes ejercerles derechos; si se incorporaran datos reales, debe verificarse que lleguen ya anonimizados desde la fuente.

**Sin rastreadores ni costos.** Sin cookies de terceros, analítica ni servicios de pago (`gatherUsageStats = false`). Mapa con teselas abiertas.

*Esta declaración es informativa y no constituye asesoría legal.*
""")
    with st.expander("⚖️ Sesgos, limitaciones y supervisión humana"):
        st.markdown("""
- **Sesgo geográfico:** la infraestructura y los sistemas de medición se concentran en alcaldías céntricas; la periferia de la ZMVM está sub-representada. Poca demanda registrada ≠ poca necesidad.
- **Siniestralidad subregistrada:** los siniestros leves y los de ciclistas suelen no reportarse; los puntos rojos son indicativos.
- **Datos históricos y agregados:** el modelo no anticipa manifestaciones, cierres viales, accidentes ni cambios de política.
- **Conjunto de demostración (simulado):** las métricas (R², RMSE, MAE) corresponden a este conjunto.
- **Supervisión humana:** los resultados apoyan, pero **no reemplazan**, el criterio de personas especialistas en movilidad y seguridad vial.
""")
    with st.expander("👥 Créditos"):
        st.markdown("**Equipo 01 · TecNM Campus Tláhuac III** — Proyecto Integrador *EcoRuta*.")
