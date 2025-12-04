# import datetime
import sys, os
import django

ruta = os.path.realpath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.append(ruta)
# Configurar el entorno de Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "inverdata.settings")
django.setup()

from decimal import Decimal
from apps.core.models import ValorPeriodoIndicadorEntidad, MetodoAnalisis, MetodoAnalisisIndicador, IndicadorFinanciero
from apps.core.models import SituacionIndicadorPeriodo  # Recuerda importar tu nuevo modelo

# from django.db.models import Q
# from django.db import transaction

from statistics import mean, median, stdev
import numpy as np

# Ejecutar script
# 1. Ubicarse en directorio de script
# 2. python recalcular_sc_sa.py --anio=2025

# Funciones robustas

def aplicar_zscore(valores, limite=2.5):
    m = mean(valores)
    s = stdev(valores)
    return [v for v in valores if abs((v - m) / s) <= limite]

def aplicar_mad(valores):
    mediana = median(valores)
    mad = median([abs(v - mediana) for v in valores])
    return Decimal(mad * 1.4826)

def winsorizar(valores, percentil=5):
    np_vals = np.array([float(v) for v in valores])
    lower = np.percentile(np_vals, percentil)
    upper = np.percentile(np_vals, 100 - percentil)
    winsor_vals = np.clip(np_vals, lower, upper)
    return [Decimal(str(v)).quantize(Decimal('0.00001'), rounding=ROUND_HALF_UP) for v in winsor_vals]

def calcular_estadisticas(valores, metodo_desv='mad', winsor=True):
    if winsor:
        valores = winsorizar(valores)
    valores = aplicar_zscore(valores, limite=2.5)
    if not valores:
        return None
    media_val = sum(valores) / len(valores)
    if metodo_desv == 'mad':
        desviacion = aplicar_mad(valores)
    else:
        desviacion = Decimal(stdev(valores))
    sc = max(media_val - Decimal('1.5') * desviacion, Decimal('0.0'))
    sa = max(media_val + Decimal('1.5') * desviacion, Decimal('0.0'))
    return {
        'media': media_val.quantize(Decimal('0.00001')),
        'desviacion': desviacion.quantize(Decimal('0.00001')),
        'sc': sc.quantize(Decimal('0.00001')),
        'sa': sa.quantize(Decimal('0.00001')),
        'n': len(valores)
    }

# Script principal adaptado
def recalcular_med_desv_sc_sa_global(anio_objetivo: int):
    metodo_camels = MetodoAnalisis.objects.get(nombre__iexact="CAMELS")
    indicadores = MetodoAnalisisIndicador.objects.filter(metodo=metodo_camels)
    segmentos = ['1', '2', '3']
    anios = [anio_objetivo - 3, anio_objetivo - 2, anio_objetivo - 1]
    anio_hasta = anios[-1]

    INDICADORES_SIN_NEGATIVOS = [
        "C1", "C2", "C3", "C4",  # Capital
        "A1", "A2", "A3", "A4",  # Activos
        "L1"                      # Liquidez
    ]

    # Rango de valores aceptables por nombre de indicador
    RANGOS_VALIDOS = {
        'SUFICIENCIA PATRIMONIAL': (-100, 200),  # Ajustado para capturar quiebras (-100) y límite positivo realista
        'INDICE DE CAPITALIZACION NETO: FK / FI': (0, 30),  # Mantenido (cumple con estándares de solvencia)
        'EXPOSICIÓN A CARTERA IMPRODUCTIVA': (0, 50),  # Reducido (máximo histórico 565.34 es atípico; >50% implica riesgo crítico)
        'RIESGO DE CARTERA DESCUBIERTA': (0, 100),  # Ajustado (615% en 2024 es error/anomalía; 100% es cobertura total)
        'LIQUIDEZ': (10, 100),  # Ajustado (mínimo 3.17 en 2024; <10% es iliquidez extrema)
        'INTERMEDIACION FINANCIERA': (60, 160),  # Ampliado (rango real 63.99-153.28; 160 cubre datos sin exceder)
        'ROE DE INTERMEDIACIÓN': (-30, 50),  # Reducido (máximo histórico 22.66; >50% es retorno excepcional)
        'ROA': (-5, 5),  # Estrechado (máximo 6.16 en 2023; >5% es alta rentabilidad para activos)
        'ROE': (-50, 50),  # Reducido (máximo histórico 31.61; >50% es atípico en sector regulado)
        'GRADO DE ABSORCIÓN DEL MARGEN FINANCIERO NETO': (0, 500),  # Ajustado (3694 en 2024 es outlier; 500 detecta distorsiones)
        'EFICIENCIA OPERATIVA': (1, 8),  # Ajustado (rango real 1.34-7.39; >8 implica ineficiencia crítica)
        'EFICIENCIA ADMINISTRATIVA DE PERSONAL': (0, 5),  # Reducido (máximo histórico 3.95; >5 es gestión inaceptable)
        'ACTIVOS PRODUCTIVOS NETOS': (60, 100),  # Ajustado (mínimo histórico 55.47; <60% indica baja productividad)
        'MOROSIDAD DE LA CARTERA TOTAL': (0, 20),  # Reducido (máximo 36.75 es crítico; >20% requiere acción inmediata)
        'COBERTURA DE LA CARTERA PROBLEMÁTICA': (50, 200),  # Reducido (máximo 404.94 es excesivo; >200% implica sobreprovisión)
        'COBERTURA DE PASIVOS CON COSTO': (80, 150),  # Ajustado (rango real 66.99-136.22; <80% es riesgo, >150% es costo innecesario)
}

    for segmento in segmentos:
        print(f"🔵 Segmento {segmento}...")

        for item in indicadores:
            indicador = item.indicador
            mejor_si_sube = item.mejor_si_sube
            nombre_indicador = indicador.nombre

            valores = ValorPeriodoIndicadorEntidad.objects.filter(
                indicador=indicador,
                entidad__segmento=segmento,
                anio__in=anios
            ).values_list('valor', flat=True)

            # Limpieza inicial y conversión
            valores = [float(v) for v in valores if v is not None]

            if not valores:
                print(f"⚠️ Sin datos para {item.codigo} segmento {segmento}.")
                continue

            # Filtro por rango financiero definido
            if nombre_indicador in RANGOS_VALIDOS:
                min_val, max_val = RANGOS_VALIDOS[nombre_indicador]
                valores = [v for v in valores if min_val <= v <= max_val]
            else:
                print(f"⚠️ Indicador '{nombre_indicador}' sin rango definido. Se omite limpieza financiera.")

            if not valores:
                print(f"⚠️ Todos los datos de {item.codigo} fueron filtrados por rango. Segmento {segmento}.")
                continue

            if item.codigo == 'C1' and segmento == '1':
                with open("output.txt", "a") as f:
                    print(valores, file=f)

            # Calcular media y desviación
            media = np.mean(valores)
            desviacion = np.std(valores, ddof=1)

            # Calcular SC y SA
            if mejor_si_sube:
                sc = media - 1.5 * desviacion
                sa = media + 1.5 * desviacion
            else:
                sc = media + 1.5 * desviacion
                sa = media - 1.5 * desviacion

            if item.codigo in INDICADORES_SIN_NEGATIVOS:
                sc = max(sc, 0.0)
                sa = max(sa, 0.0)

            SituacionIndicadorPeriodo.objects.update_or_create(
                indicador=indicador,
                segmento=segmento,
                anio=anio_hasta,
                defaults={
                    'media_historica': round(Decimal(media), 5),
                    'desviacion_historica': round(Decimal(desviacion), 5),
                    'situacion_critica': round(Decimal(sc), 5),
                    'situacion_adecuada': round(Decimal(sa), 5),
                }
            )

            print(f"✅ ({item.codigo}) {indicador.nombre} - segmento {segmento} - Año {anio_hasta}: media={media:.5f}, desv={desviacion:.5f}, SC={sc:.5f}, SA={sa:.5f}")

    print("🎯 Recalculo global completado.")




# Ejecutar el script
if __name__=='__main__':
    print("-- Registrar Situación Crítica y Situación Adecuada de Indicador -- ")
    print('Crea o actualiza los registros de SC y SA de todos los indicadores CAMELS de cada mes de un anio objetivo.')
    anio_objetivo = int(input("Ingrese el año objetivo: "))
    recalcular_med_desv_sc_sa_global(anio_objetivo)