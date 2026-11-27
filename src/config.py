"""Configuración central de EcoRuta: rutas relativas portables y catálogo de zonas de la ZMVM."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"

SEED = 42
FECHA_INICIO = "2025-06-02"   # lunes
DIAS = 28                     # 4 semanas completas (20 hábiles + 8 fin de semana)
BBOX_ZMVM = (19.0, 19.8, -99.5, -98.7)  # lat_min, lat_max, lon_min, lon_max

FRANJAS = ["Madrugada", "Pico matutino", "Mediodía/Tarde", "Pico vespertino", "Noche"]
NIVELES_RIESGO = ["Bajo", "Medio", "Alto"]

# Valores ILUSTRATIVOS (poblaciones y km aproximados). Sustituir con datos oficiales.
# f_demanda: intensidad relativa de uso; f_riesgo: intensidad relativa de siniestralidad.
ZONAS = [
    # --- Zonas céntricas (CDMX) ---
    dict(nombre="Cuauhtémoc", codigo="CUA", tipo_zona="Central", ambito="CDMX", lat=19.4326, lon=-99.1500, estaciones=6, f_demanda=1.6, km_ciclovia=78, poblacion_miles=545, f_riesgo=1.5),
    dict(nombre="Miguel Hidalgo", codigo="MHI", tipo_zona="Central", ambito="CDMX", lat=19.4285, lon=-99.2000, estaciones=5, f_demanda=1.4, km_ciclovia=52, poblacion_miles=414, f_riesgo=1.0),
    dict(nombre="Benito Juárez", codigo="BJU", tipo_zona="Central", ambito="CDMX", lat=19.3727, lon=-99.1590, estaciones=5, f_demanda=1.3, km_ciclovia=41, poblacion_miles=434, f_riesgo=0.9),
    dict(nombre="Coyoacán", codigo="COY", tipo_zona="Central", ambito="CDMX", lat=19.3467, lon=-99.1617, estaciones=3, f_demanda=0.9, km_ciclovia=28, poblacion_miles=614, f_riesgo=0.8),
    # --- Alcaldías periféricas (CDMX) ---
    dict(nombre="Gustavo A. Madero", codigo="GAM", tipo_zona="Periférica", ambito="CDMX", lat=19.4833, lon=-99.1130, estaciones=2, f_demanda=0.6, km_ciclovia=14, poblacion_miles=1173, f_riesgo=1.1),
    dict(nombre="Iztapalapa", codigo="IZT", tipo_zona="Periférica", ambito="CDMX", lat=19.3550, lon=-99.0620, estaciones=2, f_demanda=0.5, km_ciclovia=9, poblacion_miles=1835, f_riesgo=1.2),
    dict(nombre="Tláhuac", codigo="TLH", tipo_zona="Periférica", ambito="CDMX", lat=19.2870, lon=-99.0050, estaciones=2, f_demanda=0.35, km_ciclovia=11, poblacion_miles=392, f_riesgo=0.9),
    dict(nombre="Álvaro Obregón", codigo="AOB", tipo_zona="Periférica", ambito="CDMX", lat=19.3590, lon=-99.2500, estaciones=2, f_demanda=0.6, km_ciclovia=12, poblacion_miles=760, f_riesgo=0.9),
    # --- Municipios metropolitanos (Estado de México) ---
    dict(nombre="Naucalpan", codigo="NAU", tipo_zona="Periférica", ambito="Estado de México", lat=19.4786, lon=-99.2396, estaciones=2, f_demanda=0.5, km_ciclovia=8, poblacion_miles=834, f_riesgo=1.0),
    dict(nombre="Tlalnepantla", codigo="TLA", tipo_zona="Periférica", ambito="Estado de México", lat=19.5400, lon=-99.1950, estaciones=2, f_demanda=0.45, km_ciclovia=6, poblacion_miles=672, f_riesgo=0.9),
    dict(nombre="Ecatepec", codigo="ECA", tipo_zona="Periférica", ambito="Estado de México", lat=19.6010, lon=-99.0600, estaciones=2, f_demanda=0.3, km_ciclovia=4, poblacion_miles=1645, f_riesgo=1.3),
    dict(nombre="Nezahualcóyotl", codigo="NEZ", tipo_zona="Periférica", ambito="Estado de México", lat=19.4000, lon=-99.0140, estaciones=2, f_demanda=0.3, km_ciclovia=3, poblacion_miles=1077, f_riesgo=1.2),
    dict(nombre="Chalco", codigo="CHA", tipo_zona="Periférica", ambito="Estado de México", lat=19.2640, lon=-98.8970, estaciones=1, f_demanda=0.2, km_ciclovia=1, poblacion_miles=400, f_riesgo=0.7),
    dict(nombre="Texcoco", codigo="TEX", tipo_zona="Periférica", ambito="Estado de México", lat=19.5170, lon=-98.8830, estaciones=1, f_demanda=0.25, km_ciclovia=3, poblacion_miles=277, f_riesgo=0.6),
    dict(nombre="Tecámac", codigo="TEC", tipo_zona="Periférica", ambito="Estado de México", lat=19.7130, lon=-98.9690, estaciones=1, f_demanda=0.2, km_ciclovia=2, poblacion_miles=547, f_riesgo=0.7),
]
ZONA_NOMBRES = [z["nombre"] for z in ZONAS]
