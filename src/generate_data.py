"""Generador reproducible de datos crudos multi-fuente (OSEMN · Obtain).

Produce 5 archivos en data/raw/ con la estructura de las fuentes abiertas reales
(Ecobici/ADIP, INEGI-ATUS, SMN, infraestructura ciclista) e inyecta suciedad realista:
duplicados, nulos, atípicos, coordenadas inválidas y campos con datos personales (PII).

PARA USAR DATOS REALES: reemplaza los CSV de data/raw/ conservando los nombres de columna
(ver README) y vuelve a ejecutar `python -m src.pipeline --force`.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from src.config import DIAS, FECHA_INICIO, RAW, SEED, ZONAS

BASE_DEMANDA = 20.0           # viajes/hora de una estación "promedio" en hora pico
N_SINIESTROS = 1600
PLANTILLAS_CRUCE = ["Av. Principal y Eje Vial", "Calzada Troncal y Circuito", "Periférico y Av. Transversal",
                    "Av. Central y Calle Mercado", "Glorieta Norte", "Cruce Ferrocarril y Av. Escuela"]


def perfil_horario(h, fin_semana: bool):
    """Perfil relativo de demanda: bimodal en días hábiles, campana de mediodía en fin de semana."""
    h = np.asarray(h, dtype=float)
    if fin_semana:
        return 0.15 + np.exp(-0.5 * ((h - 12.5) / 3.2) ** 2)
    return (0.12 + np.exp(-0.5 * ((h - 8) / 1.2) ** 2) + 0.9 * np.exp(-0.5 * ((h - 18) / 1.4) ** 2)
            + 0.3 * np.exp(-0.5 * ((h - 13.5) / 2.5) ** 2))


def _catalogo_estaciones(rng):
    filas = []
    for z in ZONAS:
        for i in range(z["estaciones"]):
            filas.append(dict(
                estacion_id=f"{z['codigo']}-{i + 1:02d}", nombre_estacion=f"Estación {z['nombre']} {i + 1}",
                zona=z["nombre"], lat=round(z["lat"] + rng.normal(0, 0.008), 6),
                lon=round(z["lon"] + rng.normal(0, 0.008), 6), capacidad=int(rng.integers(15, 40))))
    return pd.DataFrame(filas)


def _clima(rng, horas):
    """Clima horario por zona (formato tipo SMN) + diccionario con valores verdaderos."""
    n_h = len(horas)
    lluvia_ciudad = np.zeros(n_h)
    for d in range(DIAS):
        if rng.random() < 0.5:  # temporada de lluvias: tormentas vespertinas
            ini, dur, inten = int(rng.integers(13, 19)), int(rng.integers(1, 5)), rng.gamma(2.0, 3.0)
            for k in range(dur):
                if ini + k < 24:
                    lluvia_ciudad[d * 24 + ini + k] = inten * rng.uniform(0.5, 1.3)
    h = horas.hour.values
    filas, verdad = [], {}
    for z in ZONAS:
        p = np.round(lluvia_ciudad * rng.lognormal(0, 0.35, n_h) * (rng.random(n_h) < 0.9), 1)
        t = np.round(13 + 9 * np.exp(-0.5 * ((h - 15) / 4) ** 2) - 0.15 * p + rng.normal(0, 1, n_h), 1)
        verdad[z["nombre"]] = (p, t)
        filas.append(pd.DataFrame({"zona": z["nombre"], "fecha_hora": horas, "precipitacion_mm": p, "temperatura_c": t}))
    df = pd.concat(filas, ignore_index=True)
    # --- suciedad ---
    n = len(df)
    df.loc[rng.random(n) < 0.03, "precipitacion_mm"] = np.nan       # nulos
    df.loc[rng.random(n) < 0.02, "temperatura_c"] = np.nan
    df.loc[rng.random(n) < 0.002, "precipitacion_mm"] = -9999       # valor centinela
    df = pd.concat([df, df.sample(frac=0.02, random_state=SEED)], ignore_index=True)  # duplicados
    return df.sample(frac=1, random_state=SEED).reset_index(drop=True), verdad


def _viajes(rng, est, horas, verdad):
    n_e, n_h = len(est), len(horas)
    fin = (horas.dayofweek.values >= 5)
    perf = np.where(fin[None, :], perfil_horario(horas.hour.values, True)[None, :],
                    perfil_horario(horas.hour.values, False)[None, :])
    f_zona = est["zona"].map({z["nombre"]: z["f_demanda"] for z in ZONAS}).values[:, None]
    f_est = rng.lognormal(0, 0.25, n_e)[:, None]
    precip = np.vstack([verdad[z][0] for z in est["zona"]])
    temp = np.vstack([verdad[z][1] for z in est["zona"]])
    lam = BASE_DEMANDA * f_zona * f_est * perf * np.exp(-0.06 * precip) * np.exp(-0.015 * np.abs(temp - 22))
    cuentas = rng.poisson(lam)
    est_idx = np.repeat(np.arange(n_e), n_h)
    hora_idx = np.tile(np.arange(n_h), n_e)
    fila = np.repeat(np.arange(cuentas.size), cuentas.ravel())
    n = len(fila)
    inicio = horas[hora_idx[fila]] + pd.to_timedelta(rng.integers(0, 3600, n), unit="s")
    dur = np.clip(rng.lognormal(np.log(15), 0.5, n), 1.0, 119.0)
    # --- suciedad: duraciones anómalas (<1 o >120 min) y nulos ---
    sucio = rng.random(n)
    corto, largo = sucio < 0.0125, (sucio >= 0.0125) & (sucio < 0.025)
    dur[corto] = rng.uniform(0.1, 0.9, corto.sum())
    dur[largo] = rng.uniform(150, 1400, largo.sum())
    dur = dur.round(2)
    df = pd.DataFrame({
        "viaje_id": ["V%07d" % i for i in range(n)],
        "usuario_id": ["U%05d" % i for i in rng.integers(10000, 99999, n)],       # PII
        "genero": rng.choice(["F", "M", "NB"], n, p=[0.35, 0.62, 0.03]),           # PII
        "edad": rng.integers(16, 71, n),                                           # PII
        "estacion_origen_id": est["estacion_id"].values[est_idx[fila]],
        "fecha_hora_inicio": inicio,
        "duracion_min": dur})
    df.loc[(sucio >= 0.025) & (sucio < 0.035), "duracion_min"] = np.nan
    df = pd.concat([df, df.sample(frac=0.03, random_state=SEED)], ignore_index=True)  # duplicados
    return df.sample(frac=1, random_state=SEED).reset_index(drop=True)


def _siniestros(rng, horas):
    peso = np.array([z["f_riesgo"] * (1 + 0.25 * z["estaciones"]) for z in ZONAS])
    zi = rng.choice(len(ZONAS), N_SINIESTROS, p=peso / peso.sum())
    focos = {z["nombre"]: [(rng.normal(0, 0.012), rng.normal(0, 0.012),
                            f"{PLANTILLAS_CRUCE[(k + i) % len(PLANTILLAS_CRUCE)]} ({z['nombre']})")
                           for k in range(3)] for i, z in enumerate(ZONAS)}
    pesos_h = perfil_horario(np.arange(24), False) + 0.2
    pesos_h /= pesos_h.sum()
    filas = []
    for i, k in enumerate(zi):
        z = ZONAS[k]
        if rng.random() < 0.6:  # 60% se concentra en 3 cruces críticos por zona
            dl, dn, nombre = focos[z["nombre"]][rng.choice(3, p=[0.5, 0.3, 0.2])]
            lat, lon = z["lat"] + dl + rng.normal(0, 0.0015), z["lon"] + dn + rng.normal(0, 0.0015)
        else:
            lat, lon, nombre = z["lat"] + rng.normal(0, 0.02), z["lon"] + rng.normal(0, 0.02), np.nan
        ts = pd.Timestamp(FECHA_INICIO) + pd.Timedelta(days=int(rng.integers(0, DIAS)), hours=int(rng.choice(24, p=pesos_h)),
                                                       minutes=int(rng.integers(0, 60)))
        filas.append(dict(
            id_siniestro=f"S{i:05d}", fecha_hora=ts, zona=z["nombre"], lat=round(lat, 6), lon=round(lon, 6), interseccion=nombre,
            tipo_siniestro=rng.choice(["Atropellamiento", "Choque con vehículo", "Caída de ciclista", "Choque con objeto fijo"],
                                      p=[0.25, 0.4, 0.25, 0.1]),
            gravedad=rng.choice(["Leve", "Grave", "Fatal"], p=[0.75, 0.2, 0.05]),
            nombre_lesionado=f"{rng.choice(['Ana', 'Luis', 'María', 'Jorge', 'Sofía', 'Carlos'])} {rng.choice(['Pérez', 'López', 'Ramírez', 'Cruz'])}",  # PII
            edad_lesionado=int(rng.integers(12, 75)), sexo_lesionado=rng.choice(["F", "M"])))                                                    # PII
    df = pd.DataFrame(filas)
    n = len(df)
    df.loc[rng.random(n) < 0.015, ["lat", "lon"]] = np.nan          # coordenadas nulas
    df.loc[rng.random(n) < 0.008, ["lat", "lon"]] = 0.0             # coordenadas inválidas (0,0)
    df.loc[rng.random(n) < 0.02, "gravedad"] = np.nan
    df.loc[rng.random(n) < 0.02, "tipo_siniestro"] = np.nan
    df = pd.concat([df, df.sample(frac=0.03, random_state=SEED)], ignore_index=True)
    return df.sample(frac=1, random_state=SEED).reset_index(drop=True)


def generar(verbose: bool = True) -> dict:
    RAW.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    horas = pd.date_range(FECHA_INICIO, periods=DIAS * 24, freq="h")
    est = _catalogo_estaciones(rng)
    clima, verdad = _clima(rng, horas)
    viajes = _viajes(rng, est, horas, verdad)
    sin = _siniestros(rng, horas)
    infra = pd.DataFrame([{k: z[k] for k in ("nombre", "ambito", "tipo_zona", "km_ciclovia", "poblacion_miles")} for z in ZONAS]
                         ).rename(columns={"nombre": "zona"})
    archivos = {"viajes_movilidad.csv": viajes, "clima_smn.csv": clima, "siniestros_atus.csv": sin,
                "infraestructura_ciclista.csv": infra, "estaciones.csv": est}
    for nombre, df in archivos.items():
        df.to_csv(RAW / nombre, index=False)
        if verbose:
            print(f"  ✔ data/raw/{nombre}: {len(df):,} filas")
    return {k: len(v) for k, v in archivos.items()}


if __name__ == "__main__":
    print("Generando datos crudos sintéticos (semilla fija)…")
    generar()
