import sys, os
import django

ruta = os.path.realpath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.append(ruta)
# Configurar el entorno de Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "inverdata.settings")
django.setup()

import pandas as pd
from decimal import Decimal

from apps.core.models import ValorPeriodoIndicadorEntidad
from apps.core.models import MetodoAnalisisIndicador


def actualizar_variaciones_y_tendencias(mes, anio):
    from decimal import Decimal

    actuales = ValorPeriodoIndicadorEntidad.objects.select_related('indicador', 'entidad').filter(
        mes=mes,
        anio=anio
    )

    mes_ant = 12 if mes == 1 else mes - 1
    anio_ant = anio - 1 if mes == 1 else anio

    for actual in actuales:
        anterior = ValorPeriodoIndicadorEntidad.objects.filter(
            entidad=actual.entidad,
            indicador=actual.indicador,
            mes=mes_ant,
            anio=anio_ant
        ).first()

        if not anterior:
            actual.variacion = Decimal('0')
            actual.tendencia = 0
            actual.direccion_tendencia = 0
            actual.save()
            continue

        variacion = actual.valor - anterior.valor
        variacion = round(variacion, 2)

        # Calcular dirección
        if variacion > 0:
            direccion = 1
        elif variacion < 0:
            direccion = -1
        else:
            direccion = 0

        # Obtener si mejora al subir o bajar
        metodo = MetodoAnalisisIndicador.objects.filter(indicador=actual.indicador).first()
        mejor_si_sube = metodo.mejor_si_sube if metodo else True

        # Calcular tendencia (mejora/empeora)
        if direccion == 0:
            tendencia = 0
        elif (direccion == 1 and mejor_si_sube) or (direccion == -1 and not mejor_si_sube):
            tendencia = 1
        else:
            tendencia = -1

        # Guardar
        actual.variacion = variacion
        actual.tendencia = tendencia
        actual.direccion_tendencia = direccion
        actual.save()



# Ejecutar el script
if __name__=='__main__':
    print("-- Actualizar Variaciones y tendencias Indicadores -- ")
    print('Actualiza los Las variaciones y tendencias de los indices más relevantes')
    anio_objetivo = int(input("Ingrese el año objetivo: "))
    mes_objetivo = int(input("Ingrese el mes objetivo: "))
    actualizar_variaciones_y_tendencias(mes_objetivo, anio_objetivo)