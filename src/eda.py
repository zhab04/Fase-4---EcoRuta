"""Análisis exploratorio (OSEMN · Explore). Funciones puras reutilizadas por el dashboard."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from src.config import PROCESSED

CATEGORIAS_LLUVIA = ["Sin lluvia", "Ligera (≤2.5 mm/h)", "Moderada (2.5–7.5)", "Fuerte (>7.5)"]


def perfil_horario(dem: pd.DataFrame) -> pd.DataFrame:
    """Viajes promedio por hora (suma de estaciones seleccionadas) según tipo de día."""
    if dem.empty:
        return pd.DataFrame(columns=["tipo_dia", "hora", "viajes_hora"])
    g = dem.groupby(["tipo_dia", "fecha", "hora"])["demanda_hora"].sum().reset_index()
    return g.groupby(["tipo_dia", "hora"], as_index=False)["demanda_hora"].mean().rename(columns={"demanda_hora": "viajes_hora"})


def detectar_picos(perfil: pd.DataFrame) -> dict:
    """Detecta bimodalidad en días hábiles (picos ~07–09 y ~17–19) y la forma del fin de semana."""
    out = {}
    h = perfil[perfil["tipo_dia"] == "Hábil"].set_index("hora")["viajes_hora"]
    if len(h) == 24:
        pm, pv = int(h.loc[6:10].idxmax()), int(h.loc[16:20].idxmax())
        valle = float(h.loc[11:15].min())
        out["habil"] = dict(pico_matutino=pm, pico_vespertino=pv, valor_matutino=float(h[pm]), valor_vespertino=float(h[pv]),
                            valle_mediodia=valle, bimodal=bool(h[pm] > 1.15 * valle and h[pv] > 1.15 * valle))
    f = perfil[perfil["tipo_dia"] == "Fin de semana"].set_index("hora")["viajes_hora"]
    if len(f) == 24:
        ph = int(f.idxmax())
        out["fin_semana"] = dict(pico=ph, valor_pico=float(f[ph]), unimodal_mediodia=bool(10 <= ph <= 15))
    if "habil" in out and "fin_semana" in out:
        out["razon_total_habil_vs_fin"] = float(h.sum() / max(f.sum(), 1e-9))
    return out


def efecto_lluvia(dem: pd.DataFrame) -> pd.DataFrame:
    """Demanda observada / esperada (misma estación, hora y tipo de día sin lluvia) por intensidad de lluvia."""
    if dem.empty:
        return pd.DataFrame(columns=["categoria", "horas", "indice", "cambio_pct"])
    base = (dem[dem["precipitacion_mm"] == 0].groupby(["estacion_id", "hora", "tipo_dia"])["demanda_hora"].mean().rename("esperado").reset_index())
    d = dem.merge(base, on=["estacion_id", "hora", "tipo_dia"], how="inner")
    d["categoria"] = pd.cut(d["precipitacion_mm"], [-0.01, 0, 2.5, 7.5, np.inf], labels=CATEGORIAS_LLUVIA)
    r = d.groupby("categoria", observed=True).agg(horas=("demanda_hora", "size"), obs=("demanda_hora", "sum"), esp=("esperado", "sum")).reset_index()
    r["indice"] = r["obs"] / r["esp"].replace(0, np.nan)
    r["cambio_pct"] = (r["indice"] - 1) * 100
    return r[["categoria", "horas", "indice", "cambio_pct"]]


def sesgo_territorial(dem: pd.DataFrame, infra: pd.DataFrame, sin: pd.DataFrame, estaciones: pd.DataFrame):
    """Compara zonas céntricas vs. periféricas: cobertura, demanda y siniestralidad por habitante."""
    z = infra.copy()
    z["estaciones"] = z["zona"].map(estaciones.groupby("zona").size()).fillna(0).astype(int)
    z["viajes"] = z["zona"].map(dem.groupby("zona")["demanda_hora"].sum()).fillna(0)
    z["siniestros"] = z["zona"].map(sin.groupby("zona").size()).fillna(0).astype(int)
    z["estaciones_por_100k_hab"] = (z["estaciones"] / (z["poblacion_miles"] / 100)).round(2)
    z["siniestros_por_100k_hab"] = (z["siniestros"] / (z["poblacion_miles"] / 100)).round(1)
    t = z.groupby("tipo_zona").agg(zonas=("zona", "count"), estaciones=("estaciones", "sum"), poblacion_miles=("poblacion_miles", "sum"),
                                   km_ciclovia=("km_ciclovia", "sum"), viajes=("viajes", "sum"), siniestros=("siniestros", "sum")).reset_index()
    t["km_ciclovia_por_100k_hab"] = (t["km_ciclovia"] / (t["poblacion_miles"] / 100)).round(2)
    t["estaciones_por_100k_hab"] = (t["estaciones"] / (t["poblacion_miles"] / 100)).round(2)
    t["viajes_por_estacion_hora"] = (t["viajes"] / (t["estaciones"].replace(0, np.nan) * dem["fecha_hora"].nunique())).round(2) \
        if "fecha_hora" in dem else np.nan
    t["siniestros_por_100k_hab"] = (t["siniestros"] / (t["poblacion_miles"] / 100)).round(1)
    return t, z


def main():
    dem = pd.read_csv(PROCESSED / "demanda_horaria.csv")
    infra = pd.read_csv(PROCESSED / "infraestructura.csv")
    sin = pd.read_csv(PROCESSED / "siniestros_limpios.csv")
    est = pd.read_csv(PROCESSED / "estaciones.csv")
    dem["fecha_hora"] = pd.to_datetime(dem["fecha_hora"])
    perfil = perfil_horario(dem)
    picos = detectar_picos(perfil)
    lluvia = efecto_lluvia(dem)
    t, _ = sesgo_territorial(dem, infra, sin, est)
    print("— Patrón horario —")
    if "habil" in picos:
        a = picos["habil"]
        print(f"  Hábil: pico matutino {a['pico_matutino']:02d}:00, vespertino {a['pico_vespertino']:02d}:00 · bimodal={a['bimodal']}")
    if "fin_semana" in picos:
        print(f"  Fin de semana: pico {picos['fin_semana']['pico']:02d}:00 · unimodal de mediodía={picos['fin_semana']['unimodal_mediodia']}")
    print("— Efecto de la lluvia (vs. misma estación/hora sin lluvia) —")
    print(lluvia.round(2).to_string(index=False))
    print("— Sesgo territorial —")
    print(t.round(2).to_string(index=False))
    (PROCESSED / "eda_resumen.json").write_text(json.dumps(dict(picos=picos, lluvia=lluvia.assign(categoria=lluvia["categoria"].astype(str)).to_dict("records"),
                                                               territorial=t.to_dict("records")), indent=2, ensure_ascii=False, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
