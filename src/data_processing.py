"""ETL y limpieza (OSEMN · Scrub).

- Elimina PII ANTES de cualquier agregación o guardado.
- Elimina duplicados, duraciones anómalas (<1 o >120 min) y coordenadas inválidas.
- Imputa nulos climáticos (0.0 mm de lluvia).
- Agrega por estación × hora (rejilla completa, con ceros), calcula índice de riesgo
  y Top de puntos críticos ("puntos rojos").
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from src.config import BBOX_ZMVM, FRANJAS, PROCESSED, RAW

PII_VIAJES = ["usuario_id", "genero", "edad"]
PII_SINIESTROS = ["nombre_lesionado", "edad_lesionado", "sexo_lesionado"]
PESO_GRAVEDAD = {"Leve": 1, "Grave": 3, "Fatal": 5, "No especificada": 1}
RADIO_RIESGO_KM = 1.5
DUR_MIN, DUR_MAX = 1, 120


def franja_horaria(h):
    h = np.asarray(h)
    return np.select([h <= 6, h <= 9, h <= 16, h <= 19], FRANJAS[:4], default=FRANJAS[4])


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def limpiar_viajes(df: pd.DataFrame, m: dict) -> pd.DataFrame:
    m["viajes_filas_raw"] = len(df)
    cols_pii = [c for c in PII_VIAJES if c in df.columns]
    df = df.drop(columns=cols_pii)                       # 1) PII fuera primero
    m["viajes_columnas_pii_eliminadas"] = cols_pii
    n0 = len(df)
    df = df.drop_duplicates().drop_duplicates(subset="viaje_id")
    m["viajes_duplicados_eliminados"] = n0 - len(df)
    df["fecha_hora_inicio"] = pd.to_datetime(df["fecha_hora_inicio"], errors="coerce")
    df["duracion_min"] = pd.to_numeric(df["duracion_min"], errors="coerce")
    df = df.dropna(subset=["fecha_hora_inicio", "estacion_origen_id"])
    ok = df["duracion_min"].between(DUR_MIN, DUR_MAX)   # excluye también duraciones nulas
    m["viajes_duracion_invalida_eliminados"] = int((~ok).sum())
    df = df[ok].copy()
    df["estacion_origen_id"] = df["estacion_origen_id"].astype(str).str.strip().str.upper()
    m["viajes_filas_limpias"] = len(df)
    m["eficiencia_procesamiento_pct"] = round(100 * len(df) / m["viajes_filas_raw"], 2)
    return df


def limpiar_clima(df: pd.DataFrame, m: dict) -> pd.DataFrame:
    m["clima_filas_raw"] = len(df)
    df = df.copy()
    df["fecha_hora"] = pd.to_datetime(df["fecha_hora"], errors="coerce")
    df = df.dropna(subset=["fecha_hora"]).drop_duplicates(subset=["zona", "fecha_hora"])
    p = pd.to_numeric(df["precipitacion_mm"], errors="coerce")
    p = p.where((p >= 0) & (p <= 150))                   # centinelas (-9999) y atípicos -> nulo
    m["clima_nulos_precipitacion_imputados"] = int(p.isna().sum())
    df["precipitacion_mm"] = p.fillna(0.0)               # sin dato = sin lluvia reportada
    t = pd.to_numeric(df["temperatura_c"], errors="coerce")
    t = t.where(t.between(-5, 45))
    df["temperatura_c"] = t.fillna(t.groupby(df["zona"]).transform("median"))
    m["clima_filas_limpias"] = len(df)
    return df[["zona", "fecha_hora", "precipitacion_mm", "temperatura_c"]]


def limpiar_siniestros(df: pd.DataFrame, m: dict) -> pd.DataFrame:
    m["siniestros_filas_raw"] = len(df)
    cols_pii = [c for c in PII_SINIESTROS if c in df.columns]
    df = df.drop(columns=cols_pii)
    m["siniestros_columnas_pii_eliminadas"] = cols_pii
    df = df.drop_duplicates().drop_duplicates(subset="id_siniestro")
    df["fecha_hora"] = pd.to_datetime(df["fecha_hora"], errors="coerce")
    la0, la1, lo0, lo1 = BBOX_ZMVM
    ok = df["lat"].between(la0, la1) & df["lon"].between(lo0, lo1) & df["fecha_hora"].notna()
    m["siniestros_coordenadas_invalidas_eliminadas"] = int((~ok).sum())
    df = df[ok].copy()
    df["gravedad"] = df["gravedad"].fillna("No especificada")
    df["tipo_siniestro"] = df["tipo_siniestro"].fillna("No especificado")
    df["interseccion"] = df["interseccion"].fillna("Vía no identificada")
    df["peso_gravedad"] = df["gravedad"].map(PESO_GRAVEDAD).fillna(1)
    df["hora"] = df["fecha_hora"].dt.hour
    df["franja"] = franja_horaria(df["hora"])
    m["siniestros_filas_limpias"] = len(df)
    return df.reset_index(drop=True)


def riesgo_estaciones(est: pd.DataFrame, sin: pd.DataFrame) -> pd.DataFrame:
    """Índice 0-100 = siniestros ponderados por gravedad a <= 1.5 km de la estación."""
    d = haversine_km(est["lat"].values[:, None], est["lon"].values[:, None], sin["lat"].values[None, :], sin["lon"].values[None, :])
    bruto = ((d <= RADIO_RIESGO_KM) * sin["peso_gravedad"].values[None, :]).sum(axis=1)
    est = est.copy()
    est["indice_riesgo"] = (100 * bruto / max(bruto.max(), 1)).round(1)
    est["nivel_riesgo"] = pd.qcut(est["indice_riesgo"].rank(method="first"), 3, labels=["Bajo", "Medio", "Alto"]).astype(str)
    return est


def puntos_criticos(sin: pd.DataFrame) -> pd.DataFrame:
    g = (sin[sin["interseccion"] != "Vía no identificada"]
         .groupby(["interseccion", "zona"])
         .agg(siniestros=("id_siniestro", "count"), score_riesgo=("peso_gravedad", "sum"),
              fatales=("gravedad", lambda s: int((s == "Fatal").sum())), lat=("lat", "mean"), lon=("lon", "mean"))
         .reset_index().sort_values("score_riesgo", ascending=False).reset_index(drop=True))
    g["rank"] = np.arange(1, len(g) + 1)
    return g


def agregar_demanda(viajes, clima, est) -> pd.DataFrame:
    viajes = viajes.assign(fh=viajes["fecha_hora_inicio"].dt.floor("h"))
    rango = pd.date_range(viajes["fh"].min().normalize(), viajes["fh"].max().normalize() + pd.Timedelta(hours=23), freq="h")
    grilla = pd.MultiIndex.from_product([est["estacion_id"], rango], names=["estacion_id", "fecha_hora"])
    conteo = viajes.groupby(["estacion_id", "fh"]).size()
    conteo.index.names = ["estacion_id", "fecha_hora"]
    dem = conteo.reindex(grilla, fill_value=0).rename("demanda_hora").reset_index()
    dem = dem.merge(est, on="estacion_id", how="left").merge(clima, on=["zona", "fecha_hora"], how="left")
    dem["precipitacion_mm"] = dem["precipitacion_mm"].fillna(0.0)
    dem["temperatura_c"] = dem["temperatura_c"].fillna(dem.groupby("zona")["temperatura_c"].transform("median"))
    dem["fecha"] = dem["fecha_hora"].dt.date.astype(str)
    dem["hora"] = dem["fecha_hora"].dt.hour
    dem["dia_semana"] = dem["fecha_hora"].dt.dayofweek
    dem["es_fin_semana"] = (dem["dia_semana"] >= 5).astype(int)
    dem["tipo_dia"] = np.where(dem["es_fin_semana"] == 1, "Fin de semana", "Hábil")
    dem["franja"] = franja_horaria(dem["hora"])
    return dem


def procesar(verbose: bool = True) -> dict:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    m: dict = {}
    viajes = limpiar_viajes(pd.read_csv(RAW / "viajes_movilidad.csv"), m)
    clima = limpiar_clima(pd.read_csv(RAW / "clima_smn.csv"), m)
    sin = limpiar_siniestros(pd.read_csv(RAW / "siniestros_atus.csv"), m)
    est = pd.read_csv(RAW / "estaciones.csv")
    infra = pd.read_csv(RAW / "infraestructura_ciclista.csv")

    est = riesgo_estaciones(est.merge(infra[["zona", "ambito", "tipo_zona"]], on="zona", how="left"), sin)
    viajes = viajes.rename(columns={"estacion_origen_id": "estacion_id"})
    dem = agregar_demanda(viajes, clima, est[["estacion_id", "nombre_estacion", "zona", "ambito", "tipo_zona", "lat", "lon",
                                              "capacidad", "indice_riesgo", "nivel_riesgo"]])
    pc = puntos_criticos(sin)

    infra = infra.copy()
    infra["km_por_100k_hab"] = (infra["km_ciclovia"] / (infra["poblacion_miles"] / 100)).round(2)
    est["demanda_total"] = est["estacion_id"].map(dem.groupby("estacion_id")["demanda_hora"].sum())

    dem.to_csv(PROCESSED / "demanda_horaria.csv", index=False)
    est.to_csv(PROCESSED / "estaciones.csv", index=False)
    sin.to_csv(PROCESSED / "siniestros_limpios.csv", index=False)
    pc.to_csv(PROCESSED / "puntos_criticos.csv", index=False)
    infra.to_csv(PROCESSED / "infraestructura.csv", index=False)
    m["demanda_filas_modelo"] = len(dem)
    m["cumple_meta_eficiencia_90"] = bool(m["eficiencia_procesamiento_pct"] >= 90)
    (PROCESSED / "metricas_etl.json").write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")

    if verbose:
        print(f"  Viajes: {m['viajes_filas_raw']:,} → {m['viajes_filas_limpias']:,} "
              f"(eficiencia {m['eficiencia_procesamiento_pct']}% · meta ≥ 90%: {'OK' if m['cumple_meta_eficiencia_90'] else 'NO'})")
        print(f"  PII eliminada: {m['viajes_columnas_pii_eliminadas'] + m['siniestros_columnas_pii_eliminadas']}")
        print(f"  Rejilla estación×hora: {len(dem):,} filas · Siniestros limpios: {len(sin):,}")
        print("  Top 5 puntos rojos:")
        for _, r in pc.head(5).iterrows():
            print(f"    #{r['rank']} {r['interseccion']} — score {r['score_riesgo']:.0f} ({r['siniestros']} siniestros)")
    return m


if __name__ == "__main__":
    print("ETL: limpieza, anonimización y agregación…")
    procesar()
