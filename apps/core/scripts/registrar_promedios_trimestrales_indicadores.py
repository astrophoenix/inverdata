import sys, os
import django

ruta = os.path.realpath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.append(ruta)
# Configurar el entorno de Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "inverdata.settings")
django.setup()

from apps.core.models import ValorPeriodoIndicadorEntidad, ValorPeriodoTrimestralIndicadorEntidad
from collections import defaultdict

def get_trimestre(mes):
    if mes in [1, 2, 3]:
        return 'Q1'
    elif mes in [4, 5, 6]:
        return 'Q2'
    elif mes in [7, 8, 9]:
        return 'Q3'
    elif mes in [10, 11, 12]:
        return 'Q4'

def calcular_y_guardar_promedios_trimestrales():
    datos = ValorPeriodoIndicadorEntidad.objects.all()

    # Agrupar por entidad, indicador, año y trimestre
    grupos = defaultdict(list)
    for dato in datos:
        key = (
            dato.entidad_id,
            dato.indicador_id,
            dato.anio,
            get_trimestre(dato.mes)
        )
        grupos[key].append(dato.valor)

    # Iterar sobre cada grupo, calcular promedio y guardar
    for (entidad_id, indicador_id, anio, trimestre), valores in grupos.items():
        promedio = sum(valores) / len(valores)

        obj, creado = ValorPeriodoTrimestralIndicadorEntidad.objects.update_or_create(
            entidad_id=entidad_id,
            indicador_id=indicador_id,
            anio=anio,
            trimestre=trimestre,
            defaults={'valor': promedio}
        )

    print("Promedios trimestrales guardados o actualizados exitosamente.")

if __name__=='__main__':
    print("-- Registrar Promedios Trimestrales de Indicadores CAMEL -- ")
    calcular_y_guardar_promedios_trimestrales()