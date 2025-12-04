# domain/interpretaciones/interpretaciones.py
import os
import json
from functools import lru_cache

BASE_DIR = os.path.dirname(__file__)
JSON_PATH = os.path.join(BASE_DIR, "interpretaciones_camels.json")

@lru_cache(maxsize=1)
def cargar_json_interpretaciones():
    with open(JSON_PATH, encoding="utf-8") as f:
        return json.load(f)

def obtener_interpretacion_componente(codigo_componente: str, calificacion: int) -> str:
    data = cargar_json_interpretaciones()
    componentes = data.get("componentes", {})
    return componentes.get(codigo_componente, {}).get(str(calificacion), "Interpretación no disponible.")

def obtener_interpretacion_indicador(codigo_indicador: str, calificacion: int) -> str:
    data = cargar_json_interpretaciones()
    indicadores = data.get("indicadores", {})
    return indicadores.get(codigo_indicador, {}).get("interpretaciones", {}).get(str(calificacion), "Interpretación no disponible.")

def obtener_interpretacion_riesgo_global(nivel: str) -> str:
    data = cargar_json_interpretaciones()
    return data.get("camels_global", {}).get(nivel, "Sin descripción para esta calificación.")
