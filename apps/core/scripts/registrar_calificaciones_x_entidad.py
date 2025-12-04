import sys, os
import django
import pandas as pd
from datetime import datetime
from fuzzywuzzy import process

import re
from django.utils.text import slugify
from difflib import get_close_matches

ruta = os.path.realpath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.append(ruta)
# Configurar el entorno de Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "inverdata.settings")
django.setup()

from django.db.models import Avg, StdDev
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict
import numpy as np
from datetime import datetime
from apps.core.models import (
    EntidadFinanciera,
    FirmaCalificadora,
    CalificacionRiesgo,
    CalificacionEntidad
)


# Mapeo de asteriscos a firmas
FIRMAS_ASTERISCOS = {
    '*': 'Microfinanza Calificadora de Riesgos',
    '**': 'Pacific Credit Rating',
    '****': 'Bank Watch Rating',
    '*****': 'Class International Rating',
    '******': 'Summa Ratings S.A.',
    '*******': 'Union Ratings S.A.',
    '-': 'NO DISPONE',
    '(*)': 'NO DISPONE',
}

# Utilidad para limpiar nombres
def limpiar_nombre(nombre):
    nombre = nombre.upper()
    nombre = nombre.replace("COOPERATIVA DE AHORRO Y CRÉDITO", "")
    nombre = nombre.replace("COOPERATIVA DE AHORRO Y CREDITO", "")
    nombre = nombre.replace("LIMITADA", "")
    nombre = nombre.replace("LTDA", "")
    nombre = nombre.replace("LTDA.", "")
    nombre = nombre.replace(".", "")
    return nombre.strip()

# Buscar entidad financiera por nombre
def buscar_entidad(nombre):
    nombre_limpio = limpiar_nombre(nombre)
    print(f"nombre a buscar entidad: {nombre_limpio}" )
    return EntidadFinanciera.objects.filter(nombre__icontains=nombre_limpio).first()

# Buscar firma calificadora con coincidencia tolerante
def buscar_firma(nombre):
    if not nombre:
        return None
    nombre = nombre.upper().strip()
    return FirmaCalificadora.objects.filter(nombre__icontains=nombre).first()

# Buscar firma por asteriscos
def firma_por_asterisco(asteriscos):
    nombre_firma = FIRMAS_ASTERISCOS.get(asteriscos.strip())
    if nombre_firma:
        return buscar_firma(nombre_firma)
    return None

# Detectar asteriscos en calificación
def extraer_asteriscos(calificacion):
    match = re.search(r'(\*+|\(\*\))$', calificacion.strip())
    return match.group(1) if match else None

# Limpiar calificación quitando asteriscos
def limpiar_calificacion(calificacion):
    return re.sub(r'(\*+|\(\*\))$', '', calificacion.strip()).strip()


def procesar_csv(): # Procesar CSV
	archivo_csv = '/Users/astrophoenix/Desktop/envInverData/inverdata/apps/core/scripts/calificacion_riesgo_coops.csv'
	df = pd.read_csv(archivo_csv, delimiter=';', dtype=str, encoding="utf-8")

	# Detectar columnas de fechas
	columnas_fechas = []
	for col in df.columns:
	    try:
	        fecha = datetime.strptime(col.strip(), "%Y-%m-%d").date()
	        columnas_fechas.append((col, fecha))
	    except ValueError:
	        continue

	# Recorrer registros
	for idx, row in df.iterrows():
	    nombre_entidad = row["INSTITUCION_FINANCIERA"]
	    ruc = str(row["RUC"]).strip()
	    firma_columna = str(row["FIRMA_CALIFICADORA"]).strip()

	    entidad = buscar_entidad(nombre_entidad)
	    if not entidad:
	        print(f"Entidad no encontrada: {nombre_entidad}")
	        continue

	    # Actualizar RUC si no está
	    if entidad.ruc != ruc:
	        entidad.ruc = ruc
	        entidad.save()

	    # Procesar cada fecha de corte
	    for col, fecha_corte in columnas_fechas:
	        valor = str(row[col]).strip()

	        if not valor or valor == "-":
	            continue

	        partes = valor.split('/')
	        firmas_fila = firma_columna.split('/') if '/' in firma_columna else [firma_columna]

	        for i, parte in enumerate(partes):
	            calificacion_raw = parte.strip()
	            asteriscos = extraer_asteriscos(calificacion_raw)
	            calificacion_limpia = limpiar_calificacion(calificacion_raw)
	            print(f"calificación limpia: {calificacion_limpia}")

	            # Determinar firma
	            firma = None
	            if asteriscos:
	                firma = firma_por_asterisco(asteriscos)
	            else:
	                if i < len(firmas_fila):
	                    firma = buscar_firma(firmas_fila[i])

	            if not firma:
	                print(f"Firma no encontrada para calificación '{calificacion_raw}' en entidad '{entidad.nombre}'")
	                continue

	            # Buscar objeto calificacion
	            calif_riesgo = CalificacionRiesgo.objects.filter(codigo=calificacion_limpia.upper()).first()
	            if not calif_riesgo:
	                print(f"Calificación de riesgo no encontrada: {calificacion_limpia}")
	                continue

	            # Crear o actualizar registro
	            calif_entidad, created = CalificacionEntidad.objects.update_or_create(
	                entidad=entidad,
	                firma=firma,
	                fecha_corte=fecha_corte,
	                defaults={"calificacion_riesgo": calif_riesgo},
	            )

	            print(f"{'Creada' if created else 'Actualizada'} calificación: {entidad.nombre} - {firma.nombre} - {fecha_corte} - {calif_riesgo.codigo}")


# Ejecutar el script
if __name__=='__main__':
	procesar_csv()


