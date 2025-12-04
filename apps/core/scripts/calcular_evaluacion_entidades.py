# import datetime
import sys, os
import django

ruta = os.path.realpath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.append(ruta)
# Configurar el entorno de Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "inverdata.settings")
django.setup()

from decimal import Decimal
import math
import pandas as pd
import numpy as np
from collections import defaultdict
from datetime import datetime
from django.db import transaction
from django.db.models import Avg, Q
from django.db.models import Max
from dateutil.relativedelta import relativedelta
from decimal import Decimal, ROUND_HALF_UP
from datetime import date
import calendar
from pathlib import Path
from scipy.stats import skew
from django.db.models import Sum

from apps.core.models import (EntidadFinanciera,
                            ValorPeriodoIndicador, 
                            MetodoAnalisisIndicador,
                            MetodoAnalisis,
                            PuntoCorteIndicador, 
                            IndicadorFinanciero,
                            PesoMetodoRiesgo,
                            ValorPeriodoIndicadorEntidad,
                            EvaluacionMetodoRiesgo,
                            EvaluacionIndicadorEntidad,
                            EvaluacionRiesgoEntidad,
                            CalificacionEntidad)

# Ejecutar script
# 1. Ubicarse en directorio de script
# 2. python nombrescript.py

# Z en orden creciente desde Rango 2 hasta Rango 6
Z_CONFIDENCE = [
    (Decimal("0.950000"), Decimal("1.644853627")),
    (Decimal("0.990000"), Decimal("2.326347874")),
    (Decimal("0.999900"), Decimal("3.719016485")),
    (Decimal("0.999999"), Decimal("4.753424309")),
]


PUNTOS_CORTE_EVALUACION = [
        ("A1", 7.0, 10.0),
        ("A2", 6.0, 7.0),
        ("A3", 5.0, 6.0),
        ("B1", 4.0, 5.0),
        ("B2", 3.0, 4.0),
        ("C1", 2.0, 3.0),
        ("C2", 1.0, 2.0),
        ("D", 0.0, 1.0),
        ("E", 0.0, 0.0),
    ]


# Tabla de conversión de calificación Riesgo a puntaje
CALIFICACION_RIESGO_PUNTAJE = {
    "AAA": 10.0,
    "AA": 7.0,
    "A": 6.0,
    "BBB": 5.0,
    "BB": 4.0,
    "B": 3.0,
    "C": 2.0,
    "D": 1.0,
    "E": 0.0,
}


def clasificar_puntaje_tendencia(puntaje):
    if 9 <= puntaje <= 16:
        return "A1"
    elif 6 <= puntaje < 9:
        return "A2"
    elif 3 <= puntaje < 6:
        return "A3"
    elif 0 <= puntaje < 3:
        return "B1"
    elif -3 <= puntaje < 0:
        return "B2"
    elif -6 <= puntaje < -3:
        return "C1"
    elif -9 <= puntaje < -6:
        return "C2"
    elif -12 <= puntaje < -9:
        return "D"
    elif -16 <= puntaje < -12:
        return "E"
    else:
        return "E"  # fuera de rango o valor inesperado


LOG_PATH = Path("log_variaciones_id29.txt")



def actualizar_calificacion_vigente(mes_referencia, anio_referencia):
    # Función que determina si una entidad financiera tiene calificación vigente
    # hasta 1 año respecto a la última calificación de riesgo oficial por la SEPS.

    # Fecha de corte que se toma como base para la evaluación de vigencia
    fecha_referencia = date(anio_referencia, mes_referencia, 1)
    fecha_limite = fecha_referencia - relativedelta(months=12)  # límite de vigencia: 12 meses atrás

    # Obtener el último registro de calificación por entidad
    subquery_ultimas_calificaciones = (
        CalificacionEntidad.objects
        .values('entidad_id')
        .annotate(ultima_fecha=Max('fecha_corte'))
    )

    # Crear un dict: {entidad_id: ultima_fecha_corte}
    ultimas_fechas = {
        item['entidad_id']: item['ultima_fecha']
        for item in subquery_ultimas_calificaciones
    }

    # Recorremos todas las entidades financieras
    for entidad in EntidadFinanciera.objects.all():
        fecha_ultima = ultimas_fechas.get(entidad.id)

        if fecha_ultima and fecha_ultima >= fecha_limite:
            entidad.tiene_calificacion_riesgo = True
        else:
            entidad.tiene_calificacion_riesgo = False

        entidad.save()

    print("Actualización completada.")

def log_punto_corte(obj, creado):
    if(obj.indicador_id == 1 and obj.segmento == 1 and obj.anio_base == 2025 and obj.mes_base == 3):
    #   print(f"{'🆕 Creado' if creado else '♻️ Actualizado'} PuntoCorteIndicador: {obj.valor_min} a {obj.valor_max} \n")
        print(f"{'🆕 Creado' if creado else '♻️ Actualizado'} PuntoCorteIndicador:"
          f"\n  Indicador: {obj.indicador_id}"
          f", ID : {obj.id}"
          f", Segmento : {obj.segmento}"
          f", Año/Mes  : {obj.anio_base}/{obj.mes_base}"
          f", Z / Conf : {obj.valor_z} / {obj.nivel_confianza}"
          f", Puntaje    : {obj.puntaje}"
          f", Rango    : {obj.valor_min} a {obj.valor_max}"
          f", Media    : {obj.media}"
          f", Desv     : {obj.desviacion}\n")

def evaluar_tendencia_indicador_entidad(entidad, indicador, valor_actual, anio):
    """
    Compara el valor actual del indicador con los valores de diciembre
    de los últimos 3 años y determina si hay mejora, empeora o se mantiene.

    Retorna: "MEJORA", "EMPEORA", "IGUAL"
    """

    # print(f"Indicador {indicador.nombre}" )
    # Asegúrate de que el valor actual sea Decimal para comparación segura
    if valor_actual:
        valor_actual = Decimal(valor_actual)

        # Obtener valores de diciembre (mes 12) de los últimos 3 años
        anios_previos = [anio - i for i in range(1, 4)]  # Año-1, Año-2, Año-3
        valores_pasados = (
            ValorPeriodoIndicadorEntidad.objects
            .filter(
                entidad=entidad,
                indicador=indicador,
                mes=12,
                anio__in=anios_previos
            )
            .order_by('anio')  # Orden ascendente por año
            .values_list('valor', flat=True)
        )

        # Deben existir los 3 valores anteriores para comparar correctamente
        if len(valores_pasados) < 3:
            return "IGUAL"  # o alternativamente, retornar None o lanzar excepción

        # Construir la lista completa de valores (3 del pasado + actual)
        serie = list(valores_pasados) + [valor_actual]

        # Verificar si hay tendencia ascendente
        if serie[0] < serie[1] < serie[2] < serie[3]:
            return "MEJORA"
        # Verificar si hay tendencia descendente
        elif serie[0] > serie[1] > serie[2] > serie[3]:
            return "EMPEORA"
        else:
            return "IGUAL"
    else:
        return "IGUAL"

def evaluar_tendencia_indicador_grupo_peer(indicador, segmento, valor_actual, anio):
    """
    Compara el valor actual de un indicador (a nivel general por segmento)
    con el valor de diciembre del año anterior.

    Parámetros:
        - indicador: instancia de IndicadorFinanciero
        - segmento: int (el segmento correspondiente)
        - valor_actual: decimal o str convertible a Decimal
        - anio: int del valor actual

    Retorna: "MEJORA", "EMPEORA", "IGUAL"
    """
    if valor_actual:
        valor_actual = Decimal(valor_actual)
        anio_anterior = anio - 1

        try:
            valor_pasado = (
                ValorPeriodoIndicador.objects
                .get(
                    indicador=indicador,
                    segmento=segmento,
                    mes=12,
                    anio=anio_anterior
                )
                .valor
            )
        except ValorPeriodoIndicador.DoesNotExist:
            return "IGUAL"  # o None si prefieres marcar como "no evaluable"

        if valor_actual > valor_pasado:
            return "MEJORA"
        elif valor_actual < valor_pasado:
            return "EMPEORA"
        else:
            return "IGUAL"
    else:
        return "IGUAL"

def obtener_valor_actual_entidad(entidad, indicador, anio, mes):
    try:
        valor_obj = ValorPeriodoIndicadorEntidad.objects.get(
            entidad=entidad,
            indicador=indicador,
            anio=anio,
            mes=mes
        )
        return valor_obj.valor
    except ValorPeriodoIndicadorEntidad.DoesNotExist:
        return None  # O podrías devolver Decimal('0.0') si prefieres

def normalizar_calificacion(codigo_calificacion):
    """
    Elimina los símbolos '+' o '-' de una calificación de riesgo como 'AA-', 'B++', etc.
    Retorna solo las letras (e.g., 'AA', 'B').
    """
    calificacion_normalizada = ''.join(filter(str.isalpha, codigo_calificacion.upper()))
    return calificacion_normalizada

def tiene_sesgo_o_outliers(valores, skew_threshold=2.0, outlier_percent_threshold=0.15, media_mediana_ratio=0.3):
    serie = pd.Series([float(v) for v in valores])
    skewness = skew(serie, bias=False)

    q1, q3 = np.percentile(serie, [25, 75])
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outliers = serie[(serie < lower) | (serie > upper)]
    outlier_ratio = len(outliers) / len(serie)

    media = serie.mean()
    mediana = serie.median()
    media_mediana_diff = abs(media - mediana) / media if media != 0 else 0

    # print(f"Skewness: {skewness:.2f}, % Outliers: {outlier_ratio*100:.2f}%, Media-Mediana Diff: {media_mediana_diff:.2f}")
    return (
        abs(skewness) > skew_threshold or
        outlier_ratio > outlier_percent_threshold or
        media_mediana_diff > media_mediana_ratio
    )


def hay_outliers_iqr(valores, umbral_iqr=2.5):
    serie = pd.Series([float(v) for v in valores])
    q1, q3 = np.percentile(serie, [25, 75])
    iqr = q3 - q1
    lower_bound = q1 - umbral_iqr * iqr
    upper_bound = q3 + umbral_iqr * iqr
    outliers = serie[(serie < lower_bound) | (serie > upper_bound)]
    return len(outliers) > 0


def winsorizar_valores(valores, limite_inferior_percentil=2.5, limite_superior_percentil=97.5, filtrar_outliers=True):
    serie = pd.Series([float(v) for v in valores])

    if filtrar_outliers:
        # Quitar valores extremos antes de calcular percentiles
        q1, q3 = np.percentile(serie, [25, 75])
        iqr = q3 - q1
        lower = q1 - 2.5 * iqr
        upper = q3 + 2.5 * iqr
        serie_filtrada = serie[(serie >= lower) & (serie <= upper)]
    else:
        serie_filtrada = serie

    lower_clip = np.percentile(serie_filtrada, limite_inferior_percentil)
    upper_clip = np.percentile(serie_filtrada, limite_superior_percentil)

    return serie.clip(lower_clip, upper_clip).tolist()



def crear_punto_corte(indicador_id, segmento, anio, mes, nivel_confianza, z, valor_min, valor_max, puntaje, media_pct, desviacion_pct):
    obj, creado = PuntoCorteIndicador.objects.update_or_create(
        indicador_id=indicador_id,
        segmento=segmento,
        anio_base=anio,
        mes_base=mes,
        nivel_confianza=(nivel_confianza * Decimal(100)).quantize(Decimal("0.0001")) if nivel_confianza is not None else Decimal("0.0000"),
        valor_z=z.quantize(Decimal("0.00001")) if z is not None else Decimal("0.00000"),
        defaults={
            'valor_min': valor_min,
            'valor_max': valor_max,
            'puntaje': puntaje,
            'media': media_pct,
            'desviacion': desviacion_pct,
        }
    )
    # log_punto_corte(obj, creado)

def calcular_y_guardar_puntos_corte(mes, anio):

    registros = ValorPeriodoIndicador.objects.filter(
        Q(anio__lt=anio) | Q(anio=anio, mes__lte=mes)
    ).values_list('indicador_id', 'segmento', 'anio', 'mes', 'valor')

    agrupados = defaultdict(lambda: defaultdict(dict))  # {indicador_id: {segmento: {(anio, mes): valor}}}
    for indicador_id, segmento, anio, mes, valor in registros:
        agrupados[indicador_id][segmento][(anio, mes)] = valor
    

    for indicador_id, segmentos in agrupados.items():
        for segmento, valores in segmentos.items():
            fechas_ordenadas = sorted(valores.keys(), reverse=True)
            if len(fechas_ordenadas) < 48:
                continue  # Necesitamos al menos 48 meses

            ult_anio, ult_mes = fechas_ordenadas[0]

            log_variaciones = []
            ultimos_valores = []

            debug_lines = []

            for i in range(36):  # Últimos 36 meses para variaciones y media
                # === MEDIA ARITMÉTICA ===
                mes_actual = ult_mes - i
                anio_actual = ult_anio
                while mes_actual <= 0:
                    mes_actual += 12
                    anio_actual -= 1

                valor_crudo = valores.get((anio_actual, mes_actual))
                if valor_crudo and valor_crudo > 0:
                    ultimos_valores.append(valor_crudo / 100)

                # === VARIACIONES INTERANUALES LOGARÍTMICAS ===
                anio_pasado = anio_actual - 1
                mes_pasado = mes_actual
                val_actual = valores.get((anio_actual, mes_actual))
                val_pasado = valores.get((anio_pasado, mes_pasado))

                if val_actual and val_pasado and val_actual > 0 and val_pasado > 0:
                    try:
                        val_actual /= 100
                        val_pasado /= 100
                        log_var = math.log(val_actual / val_pasado)
                        log_variaciones.append(log_var)
                        if indicador_id == 20:
                            debug_lines.append(
                                f"{anio_pasado}-{mes_pasado} ({val_pasado:.4f}) → "
                                f"{anio_actual}-{mes_actual} ({val_actual:.4f}) | log_var: {log_var:.5f}"
                            )
                    except Exception as e:
                        if indicador_id == 20:
                            debug_lines.append(f"ERROR log({val_actual}/{val_pasado}): {e}")
                        continue

            if len(log_variaciones) < 30 or len(ultimos_valores) < 30:
                continue  # No suficientes datos confiables


            indicador = IndicadorFinanciero.objects.get(pk=indicador_id)
            if hay_outliers_iqr(ultimos_valores) or tiene_sesgo_o_outliers(ultimos_valores):
                # print(f"⚠ Aplicando winsorización en {indicador.nombre} por presencia de outliers o sesgo...")
                ultimos_trimestres_valores = winsorizar_valores(ultimos_valores)

            media_log = np.mean(log_variaciones)
            desviacion_log = np.std(log_variaciones)
            media_aritmetica = np.mean(ultimos_valores)

            media = Decimal(media_aritmetica)
            desviacion = Decimal(desviacion_log)
            # if indicador_id == 20 and segmento == 1:
            #     media = (Decimal('0.11323')).quantize(Decimal("0.00001"))
            #     desviacion = (Decimal('0.0343')).quantize(Decimal("0.00001"))

            media_pct = (media * Decimal(100)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            desviacion_pct = (desviacion * Decimal(100)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            try:
                metodo_analisis = MetodoAnalisisIndicador.objects.get(indicador=indicador)
                with transaction.atomic():
                    #print(f"mejor_si_sube: {metodo_analisis.mejor_si_sube}")
                    if metodo_analisis.mejor_si_sube:
                        # Rango 1: Muy buen desempeño (media en adelante)
                        crear_punto_corte(
                            indicador_id=indicador_id,
                            segmento=segmento,
                            anio=ult_anio,
                            mes=ult_mes,
                            nivel_confianza=Decimal("0.0001"),  # Valor ficticio simbólico
                            z=Decimal("0.00001"), # Valor ficticio simbólico
                            valor_min=media_pct, # Inicia desde la media en porcentaje
                            valor_max=None,
                            puntaje=10, # Puntaje excelente = 10
                            media_pct=media_pct,
                            desviacion_pct=desviacion_pct
                        )

                        # Rangos 2 a 5
                        for i, (nivel_confianza, z) in enumerate(Z_CONFIDENCE):
                            puntaje = 10 - ((i + 1) * 2)

                            if i == 0:
                                valor_max = media_pct
                            else:
                                z_ant = Z_CONFIDENCE[i - 1][1]
                                valor_max = (media - (z_ant * desviacion * media)) * Decimal(100)
                                valor_max = valor_max.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

                            valor_min = (media - (z * desviacion * media)) * Decimal(100)
                            valor_min = valor_min.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

                            crear_punto_corte(
                                indicador_id=indicador_id,
                                segmento=segmento,
                                anio=ult_anio,
                                mes=ult_mes,
                                nivel_confianza=nivel_confianza,
                                z=z,
                                valor_min=valor_min,
                                valor_max=valor_max,
                                puntaje=puntaje,
                                media_pct=media_pct,
                                desviacion_pct=desviacion_pct
                            )

                        # Rango 6: desempeño muy bajo (por debajo del último rango)
                        nivel_confianza, z_final = Z_CONFIDENCE[-1]
                        valor_max = (media - (z_final * desviacion * media)) * Decimal(100)
                        valor_max = valor_max.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

                        # Aqui se está sobreescribiendo un valor por eso son 5 y deben 6
                        crear_punto_corte(
                            indicador_id=indicador_id,
                            segmento=segmento,
                            anio=ult_anio,
                            mes=ult_mes,
                            nivel_confianza=Decimal("0.0002"), # Valor ficticio simbólico
                            z=Decimal("0.00002"), # Valor ficticio simbólico
                            valor_min=None,
                            valor_max=valor_max, 
                            puntaje=0, # Puntaje crítico = 0
                            media_pct=media_pct,
                            desviacion_pct=desviacion_pct
                        )
                    else:
                        # Rango 1: Muy buen desempeño (por debajo de la media)
                        crear_punto_corte(
                            indicador_id=indicador_id,
                            segmento=segmento,
                            anio=ult_anio,
                            mes=ult_mes,
                            nivel_confianza=Decimal("0.0001"),
                            z=Decimal("0.00001"),
                            valor_min=None,
                            valor_max=media_pct,
                            puntaje=10,
                            media_pct=media_pct,
                            desviacion_pct=desviacion_pct
                        )

                        for i, (nivel_confianza, z) in enumerate(Z_CONFIDENCE):
                            puntaje = 10 - ((i + 1) * 2)

                            if i == 0:
                                valor_min = media_pct
                            else:
                                z_ant = Z_CONFIDENCE[i - 1][1]
                                valor_min = (media + (z_ant * desviacion * media)) * Decimal(100)
                                valor_min = valor_min.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

                            valor_max = (media + (z * desviacion * media)) * Decimal(100)
                            valor_max = valor_max.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

                            crear_punto_corte(
                                indicador_id=indicador_id,
                                segmento=segmento,
                                anio=ult_anio,
                                mes=ult_mes,
                                nivel_confianza=nivel_confianza,
                                z=z,
                                valor_min=valor_min,
                                valor_max=valor_max,
                                puntaje=puntaje,
                                media_pct=media_pct,
                                desviacion_pct=desviacion_pct
                            )

                        # Rango 6: desempeño muy malo (por encima del último rango)
                        nivel_confianza, z_final = Z_CONFIDENCE[-1]
                        valor_min = (media + (z_final * desviacion * media)) * Decimal(100)
                        valor_min = valor_min.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

                        crear_punto_corte(
                            indicador_id=indicador_id,
                            segmento=segmento,
                            anio=ult_anio,
                            mes=ult_mes,
                            nivel_confianza=Decimal("0.0002"),
                            z=Decimal("0.00002"),
                            valor_min=valor_min,
                            valor_max=None,
                            puntaje=0,
                            media_pct=media_pct,
                            desviacion_pct=desviacion_pct
                        )


            except MetodoAnalisisIndicador.DoesNotExist:
                pass
            except Exception as e:
                print(f"❌ Error guardando puntos de corte para indicador {indicador.nombre}: {e}")


def calcular_y_guardar_evaluacion_indicador_entidad(entidad, indicador, anio, mes):
    # Calcular los tres últimos meses
    fechas = []
    for i in range(3):
        m = mes - i
        a = anio
        while m <= 0:
            m += 12
            a -= 1
        fechas.append((a, m))

    # Obtener los últimos 3 valores
    valores = ValorPeriodoIndicadorEntidad.objects.filter(
        entidad=entidad,
        indicador=indicador,
        anio__in=[f[0] for f in fechas],
        mes__in=[f[1] for f in fechas]
    ).order_by('-anio', '-mes')

    if valores.count() < 3:
        return None  # No hay suficientes datos

    # Media móvil
    media_movil = sum([v.valor for v in valores]) / 3

    # Buscar puntos de corte del mes más reciente disponible
    p = sorted(fechas)[-1]  # fecha más actual (anio, mes)
    umbrales = PuntoCorteIndicador.objects.filter(
        indicador=indicador,
        segmento=entidad.segmento,
        anio_base__lte=p[0],
        mes_base__lte=p[1]
    ).order_by('-anio_base', '-mes_base')

    if not umbrales.exists():
        return None  # No hay puntos de corte

    # Evaluar media_movil en cada rango de umbral
    for i, umbral in enumerate(umbrales):
        min_val = umbral.valor_min if umbral.valor_min is not None else float('-inf')
        max_val = umbral.valor_max if umbral.valor_max is not None else float('inf')
        if min_val <= media_movil <= max_val:
            punto_corte = umbral
            break
    

    # Obtener ponderaciones
    try:
        metodo_analisis = MetodoAnalisisIndicador.objects.get(indicador=indicador)
        ponderacion_indicador = metodo_analisis.ponderacion / 100
        peso_categoria = metodo_analisis.categoria.peso / 100
    except MetodoAnalisisIndicador.DoesNotExist:
        return None

    puntaje_ponderado = Decimal(punto_corte.puntaje) * ponderacion_indicador * peso_categoria
    puntaje_ponderado = puntaje_ponderado.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # print(f"➤ Guardando Evaluación: "
    #   f"Entidad={entidad.nombre}, Indicador={indicador.nombre}/{indicador.pk},"
    #   f"Año={anio}, Mes={mes}, Punto de Corte desde {punto_corte.valor_min} hasta {punto_corte.valor_max} \n"
    #   f"  Media Móvil: {round(media_movil, 5)}\n"
    #   f"  Puntaje: {punto_corte.puntaje}\n"
    #   f"  Puntaje Ponderado: {puntaje_ponderado}\n"
    #   f"  Ponderación Indicador: {ponderacion_indicador}\n"
    #   f"  Peso Categoría: {peso_categoria}")

    EvaluacionIndicadorEntidad.objects.update_or_create(
        entidad=entidad,
        indicador=indicador,
        mes=mes,
        anio=anio,
        defaults={
            "punto_corte": punto_corte,
            "media_movil": round(media_movil, 5),
            "puntaje": punto_corte.puntaje,
            "puntaje_ponderado": puntaje_ponderado,
            "ponderacion_indicador": ponderacion_indicador,
            "peso_categoria": peso_categoria,
        },
    )


def obtener_codigo_evaluacion(total_puntaje_ponderado):
    
    for codigo, min_val, max_val in PUNTOS_CORTE_EVALUACION:
        if min_val <= total_puntaje_ponderado < max_val:
            return codigo
    # Caso especial exacto para E (0.0)
    if total_puntaje_ponderado == 0.0:
        return "E"

    return None  # Fuera de rango, si aplica

def obtener_ultimo_periodo_punto_corte():
    
    """ Devuelve la tupla (anio, mes) más reciente de los puntos de corte registrados """
    ultimo = PuntoCorteIndicador.objects.order_by('-anio_base', '-mes_base').first()
    if not ultimo:
        raise ValueError("No se han registrado puntos de corte aún.")
    return ultimo.anio_base, ultimo.mes_base

def calcular_evaluacion_metodo_riesgo_camels(entidad, anio, mes):
    """
    Calcula la suma del puntaje ponderado para una entidad, año, mes y método,
    y actualiza o crea el registro en EvaluacionMetodoRiesgo.
    """
    # Obtener la suma de puntaje_ponderado para los indicadores del método especificado
    metodo = MetodoAnalisis.objects.get(nombre__iexact="CAMELS")
    suma_puntaje = EvaluacionIndicadorEntidad.objects.filter(
        entidad=entidad,
        anio=anio,
        mes=mes,
        punto_corte__indicador__metodoanalisisindicador__metodo=metodo
    ).aggregate(total=Sum('puntaje_ponderado'))['total'] or 0

    # Obtener la evaluación correspondiente (puedes ajustar la lógica)
    evaluacion = obtener_codigo_evaluacion(suma_puntaje)

    # print(f"Suma_puntaje: {suma_puntaje}, Evaluacion: {evaluacion}")


    # Crear o actualizar el registro
    EvaluacionMetodoRiesgo.objects.update_or_create(
        entidad=entidad,
        anio=anio,
        mes=mes,
        metodo=metodo,
        defaults={
            "puntaje": suma_puntaje,
            "evaluacion": evaluacion
        }
    )
    #return obj


def calcular_puntaje_tendencia(tendencias_entidad, tendencias_grupo_peer):
    # ENTIDAD
    if "MEJORA" in tendencias_entidad:
        mejora_entidad = sum(1 for t in tendencias_entidad if t == "MEJORA")
    else:
        mejora_entidad = -1 * sum(1 for t in tendencias_entidad if t == "EMPEORA")

    # PEER
    if "MEJORA" in tendencias_grupo_peer:
        mejora_peer = sum(1 for t in tendencias_grupo_peer if t == "MEJORA")
    else:
        mejora_peer = -1 * sum(1 for t in tendencias_grupo_peer if t == "EMPEORA")

    # Puntaje final
    puntaje = min(mejora_entidad, mejora_peer)
    return puntaje


def calcular_evaluacion_metodo_riesgo_tendencia(entidad, indicadores, anio, mes):
    tendencias_entidad = []
    tendencias_grupo_peer = []
    segmento = entidad.segmento
    for indicador in indicadores:
        valor_actual = obtener_valor_actual_entidad(entidad, indicador, anio, mes)
        tendencia_entidad = evaluar_tendencia_indicador_entidad(entidad, indicador, valor_actual, anio)
        tendencias_entidad.append(tendencia_entidad)
        
        tendencia_peer = evaluar_tendencia_indicador_grupo_peer(indicador, segmento, valor_actual, anio)
        tendencias_grupo_peer.append(tendencia_peer)


    # Puntaje de tendencia (mejora o empeora)
    puntaje = calcular_puntaje_tendencia(tendencias_entidad, tendencias_grupo_peer)

    # Clasificación según puntaje
    codigo = clasificar_puntaje_tendencia(puntaje)

    # Guardar en base de datos
    metodo = MetodoAnalisis.objects.get(nombre__iexact="TENDENCIA")
    EvaluacionMetodoRiesgo.objects.update_or_create(
        entidad=entidad,
        anio=anio,
        mes=mes,
        metodo=metodo,
        defaults={
            "puntaje": puntaje,
            "evaluacion": codigo
        }
    )


def calcular_evaluacion_metodo_riesgo_calificadora(entidad, anio, mes):
    """
    Guarda o actualiza la evaluación de riesgo basada en la última calificación
    de una calificadora para la entidad dada.

    Args:
        entidad (EntidadFinanciera): La entidad financiera a evaluar.
        anio (int): Año del periodo a evaluar.
        mes (int): Mes del periodo a evaluar.
        metodo (MetodoRiesgo): Método que representa "Calificación de Riesgo de Calificadora".
    """
    # Obtener la última calificación disponible para la entidad
    ultima_calificacion = (
        CalificacionEntidad.objects
        .filter(entidad=entidad)
        .order_by("-fecha_corte")
        .select_related("calificacion_riesgo")
        .first()
    )

    if not ultima_calificacion or not ultima_calificacion.calificacion_riesgo:
        # No hay calificación registrada
        return

    codigo_calificacion = ultima_calificacion.calificacion_riesgo.codigo.upper()

    codigo_calificacion_normalizado = normalizar_calificacion(codigo_calificacion)

    # Obtener el puntaje de la tabla estática
    puntaje = CALIFICACION_RIESGO_PUNTAJE.get(codigo_calificacion_normalizado)

    if puntaje is None:
        # Si el código no está en la tabla, no se guarda nada
        return

    # Guardar o actualizar en EvaluacionMetodoRiesgo
    metodo = MetodoAnalisis.objects.get(nombre__iexact="CALIFICADORA")
    obj, created = EvaluacionMetodoRiesgo.objects.update_or_create(
        entidad=entidad,
        anio=anio,
        mes=mes,
        metodo=metodo,
        defaults={
            "puntaje": puntaje,
            "evaluacion": codigo_calificacion_normalizado
        }
    )

# Método que calcula la evaluación final de la Entidad (puntaje total y código evaluación)
def calcular_riesgo_contraparte(entidad, anio, mes):
    pesos_metodo = PesoMetodoRiesgo.objects.filter(tiene_calificacion_riesgo=entidad.tiene_calificacion_riesgo)
    
    total = Decimal(0)
    for peso_metodo in pesos_metodo:
        try:
            resultado = EvaluacionMetodoRiesgo.objects.get(
                entidad=entidad,
                anio=anio,
                mes=mes,
                metodo=peso_metodo.metodo
            )
            total += resultado.puntaje * (peso_metodo.peso / 100)
            print(f"Evaluación: {resultado.evaluacion}, Puntaje {resultado.puntaje}, Peso: {peso_metodo.peso}, Metodo: {peso_metodo.metodo}, total {total}")
        except EvaluacionMetodoRiesgo.DoesNotExist:
            continue

    # Buscar código de evaluación
    codigo = obtener_codigo_evaluacion(total)  # función que busca el código en la tabla de cortes
    puntaje_total = total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    print(f"** Resumen Final Entidad ** \n Evaluación: {codigo},  Puntaje: {puntaje_total}")
    print("---------------------------------------------")

    EvaluacionRiesgoEntidad.objects.update_or_create(
        entidad=entidad, anio=anio, mes=mes,
        defaults={
            'puntaje_total': puntaje_total,
            'evaluacion_total': codigo
        }
    )
    

def guardar_evaluacion_indicador_entidades(entidades, indicadores, anio, mes):
    for entidad in entidades:
        for indicador in indicadores:
            try:
                calcular_y_guardar_evaluacion_indicador_entidad(entidad, indicador, anio, mes)
                # print(f"✓ {entidad.nombre} - {indicador.nombre}")
            except Exception as e:
                print(f"✗ {entidad.nombre} - {indicador.nombre}: {e}")


def run_main():
    
    print("-- Calcula la Evaluación Final de Todas las entidades -- ")
    mes = 3
    anio = 2025

    print(f"anio: {anio} mes: {mes}")

    # 1. Actualizar si una entidad tiene calificación de riesgo
    actualizar_calificacion_vigente(mes, anio)

    # # 2. Calcular Puntos de Cortes(Umbrales) para todos los indicadores y por segmento
    calcular_y_guardar_puntos_corte(mes, anio)

    # 3. Obtener indicadores a evaluar
    indicadores_metodo = MetodoAnalisisIndicador.objects.select_related('indicador').all()
    indicadores = set(i.indicador for i in indicadores_metodo)

    # # 4. Evaluar indicadores para cada entidad activa
    ACTIVO = 'A'
    entidades = EntidadFinanciera.objects.filter(estado=ACTIVO)
    guardar_evaluacion_indicador_entidades(entidades, indicadores, anio, mes)

    # 4. Evaluar Riesgo para cada entidad activa
    for entidad in entidades:
        print(f"Entidad: {entidad.nombre} SEGMENTO: {entidad.segmento}")
        calcular_evaluacion_metodo_riesgo_camels(entidad, anio, mes)
        calcular_evaluacion_metodo_riesgo_tendencia(entidad, indicadores, anio, mes)
        calcular_evaluacion_metodo_riesgo_calificadora(entidad, anio, mes)
        calcular_riesgo_contraparte(entidad, anio, mes)

# Ejecutar el script
if __name__=='__main__':
    run_main()
