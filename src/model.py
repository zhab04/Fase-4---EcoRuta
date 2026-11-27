"""Modelado (OSEMN · Model): Random Forest Regressor para estimar Demanda_Hora por estación.

Aviso: opera sobre datos históricos agregados; NO predice eventos extraordinarios en tiempo real
(manifestaciones, cierres viales, accidentes, fallas del sistema, etc.).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from src.config import MODELS, PROCESSED, SEED, ZONA_NOMBRES

FEATURES = ["hora", "hora_sin", "hora_cos", "dia_semana", "es_fin_semana", "precipitacion_mm", "temperatura_c",
            "lat", "lon", "indice_riesgo", "tipo_zona_cod", "zona_cod"]
MODEL_PATH = MODELS / "random_forest_demanda.joblib"
ADVERTENCIA = ("Modelo entrenado con datos históricos agregados. No anticipa eventos extraordinarios en tiempo real "
               "(manifestaciones, cierres viales, accidentes) ni sustituye el criterio y la supervisión humana.")


def construir_features(df: pd.DataFrame) -> pd.DataFrame:
    X = pd.DataFrame(index=df.index)
    X["hora"] = df["hora"]
    X["hora_sin"] = np.sin(2 * np.pi * df["hora"] / 24)
    X["hora_cos"] = np.cos(2 * np.pi * df["hora"] / 24)
    X["dia_semana"] = df["dia_semana"]
    X["es_fin_semana"] = df["es_fin_semana"]
    X["precipitacion_mm"] = df["precipitacion_mm"]
    X["temperatura_c"] = df["temperatura_c"]
    X["lat"], X["lon"], X["indice_riesgo"] = df["lat"], df["lon"], df["indice_riesgo"]
    X["tipo_zona_cod"] = (df["tipo_zona"] == "Central").astype(int)
    X["zona_cod"] = df["zona"].map({z: i for i, z in enumerate(ZONA_NOMBRES)}).fillna(-1).astype(int)
    return X[FEATURES]


def entrenar(verbose: bool = True) -> dict:
    MODELS.mkdir(parents=True, exist_ok=True)
    dem = pd.read_csv(PROCESSED / "demanda_horaria.csv")
    X, y = construir_features(dem), dem["demanda_hora"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.20, random_state=SEED)
    rf = RandomForestRegressor(n_estimators=150, max_depth=12, random_state=SEED, n_jobs=-1)
    rf.fit(X_tr, y_tr)
    pred = rf.predict(X_te)
    metricas = dict(r2=float(r2_score(y_te, pred)), rmse=float(np.sqrt(mean_squared_error(y_te, pred))),
                    mae=float(mean_absolute_error(y_te, pred)), n_train=int(len(X_tr)), n_test=int(len(X_te)))
    imp = (pd.DataFrame({"variable": FEATURES, "importancia": rf.feature_importances_})
           .sort_values("importancia", ascending=False).reset_index(drop=True))
    joblib.dump(dict(model=rf, features=FEATURES, metricas=metricas, importancias=imp), MODEL_PATH, compress=3)
    (MODELS / "metricas_modelo.json").write_text(json.dumps(metricas, indent=2), encoding="utf-8")
    if verbose:
        print(f"  R² = {metricas['r2']:.3f} · RMSE = {metricas['rmse']:.2f} · MAE = {metricas['mae']:.2f} "
              f"(train {metricas['n_train']:,} / test {metricas['n_test']:,})")
        print("  Importancia de variables (top 5):")
        for _, r in imp.head(5).iterrows():
            print(f"    {r['variable']:<18}{r['importancia']:.3f}")
        print(f"  ⚠ {ADVERTENCIA}")
    return metricas


def cargar_modelo() -> dict:
    return joblib.load(MODEL_PATH)


def predecir_dia(bundle: dict, estacion: dict, fin_semana: bool, lluvia_mm: float, temperatura_c: float,
                 ventana_lluvia=(0, 23)) -> pd.DataFrame:
    """Proyección de 24 h para una estación. `estacion` requiere: zona, tipo_zona, lat, lon, indice_riesgo."""
    horas = np.arange(24)
    df = pd.DataFrame({"hora": horas, "dia_semana": 5 if fin_semana else 2, "es_fin_semana": int(fin_semana),
                       "precipitacion_mm": np.where((horas >= ventana_lluvia[0]) & (horas <= ventana_lluvia[1]), lluvia_mm, 0.0),
                       "temperatura_c": temperatura_c, "lat": estacion["lat"], "lon": estacion["lon"],
                       "indice_riesgo": estacion["indice_riesgo"], "zona": estacion["zona"], "tipo_zona": estacion["tipo_zona"]})
    return pd.DataFrame({"hora": horas, "demanda_estimada": bundle["model"].predict(construir_features(df))})


if __name__ == "__main__":
    print("Entrenando Random Forest (150 árboles, profundidad 12, split 80/20)…")
    entrenar()
