import sys, os
import django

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
    ValorPeriodoTrimestralIndicadorEntidad,
    EstadisticaHistoricaIndicador,
    IndicadorFinanciero
)

TRIMESTRES_ORDEN = ['Q1', 'Q2', 'Q3', 'Q4']

def obtener_ultimos_12_trimestres_completos(anio_actual, trimestre_actual):
    """Obtiene los 12 trimestres anteriores al trimestre actual."""
    trimestres = []
    trimestre_idx = TRIMESTRES_ORDEN.index(trimestre_actual) - 1  # Excluir trimestre actual

    if trimestre_idx < 0:
        trimestre_idx = 3
        anio_actual -= 1

    for _ in range(12):
        trimestres.append((anio_actual, TRIMESTRES_ORDEN[trimestre_idx]))
        trimestre_idx -= 1
        if trimestre_idx < 0:
            trimestre_idx = 3
            anio_actual -= 1

    trimestres.reverse()
    return trimestres

def calcular_estadisticas_historicas_indicadores(anio_actual, trimestre_actual):
    ultimos_trimestres = obtener_ultimos_12_trimestres_completos(anio_actual, trimestre_actual)
    
    # Agrupar valores por (indicador_id, segmento)
    valores_por_indicador_segmento = defaultdict(list)

    for anio, trimestre in ultimos_trimestres:
        registros = ValorPeriodoTrimestralIndicadorEntidad.objects.filter(anio=anio, trimestre=trimestre)
        for registro in registros:
            clave = (registro.indicador_id, registro.entidad.segmento)
            valores_por_indicador_segmento[clave].append(float(registro.valor))

    for (indicador_id, segmento), valores in valores_por_indicador_segmento.items():
        if len(valores) < 2:
            continue  # Se necesita al menos 2 valores para std dev

        media = np.mean(valores)
        desviacion = np.std(valores, ddof=1)

        indicador = IndicadorFinanciero.objects.get(id=indicador_id)

        EstadisticaHistoricaIndicador.objects.update_or_create(
            indicador=indicador,
            segmento=segmento,
            trimestre_desde=ultimos_trimestres[0][1],
            anio_desde=ultimos_trimestres[0][0],
            trimestre_hasta=ultimos_trimestres[-1][1],
            anio_hasta=ultimos_trimestres[-1][0],
            defaults={
                'media': Decimal(media).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP),
                'desviacion': Decimal(desviacion).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP),
            }
        )

def calcular_estadisticas_historicas_indicadores_old(anio_actual, trimestre_actual):
    ultimos_trimestres = obtener_ultimos_12_trimestres_completos(anio_actual, trimestre_actual)
    
    # Agrupar valores por indicador
    valores_por_indicador = defaultdict(list)

    for anio, trimestre in ultimos_trimestres:
        registros = ValorPeriodoTrimestralIndicadorEntidad.objects.filter(anio=anio, trimestre=trimestre)
        for registro in registros:
            valores_por_indicador[registro.indicador_id].append(float(registro.valor))

    for indicador_id, valores in valores_por_indicador.items():
        if len(valores) < 2:
            continue  # Se necesita al menos 2 valores para std dev

        media = np.mean(valores)
        desviacion = np.std(valores, ddof=1)

        indicador = IndicadorFinanciero.objects.get(id=indicador_id)

        EstadisticaHistoricaIndicador.objects.update_or_create(
            indicador=indicador,
            trimestre_desde=ultimos_trimestres[0][1],
            anio_desde=ultimos_trimestres[0][0],
            trimestre_hasta=ultimos_trimestres[-1][1],
            anio_hasta=ultimos_trimestres[-1][0],
            defaults={
                'media': Decimal(media).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP),
                'desviacion': Decimal(desviacion).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP),
            }
        )



if __name__=='__main__':
    anio_actual = 2025
    trimestre_actual = 'Q2'
    calcular_estadisticas_historicas_indicadores(anio_actual, trimestre_actual)