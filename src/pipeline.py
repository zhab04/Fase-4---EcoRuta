"""Ejecuta el pipeline OSEMN completo: python -m src.pipeline [--force]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import data_processing, eda, generate_data, model
from src.config import PROCESSED, RAW


def artefactos_listos() -> bool:
    return (PROCESSED / "demanda_horaria.csv").exists() and model.MODEL_PATH.exists()


def run_all(force: bool = False, verbose: bool = True):
    if not force and artefactos_listos():
        return
    if force or not (RAW / "viajes_movilidad.csv").exists():
        print("[1/4] Obtain: generando datos crudos…") if verbose else None
        generate_data.generar(verbose)
    print("[2/4] Scrub: ETL…") if verbose else None
    data_processing.procesar(verbose)
    if verbose:
        print("[3/4] Explore: EDA…")
        eda.main()
    print("[4/4] Model: Random Forest…") if verbose else None
    model.entrenar(verbose)


if __name__ == "__main__":
    run_all(force="--force" in sys.argv)
