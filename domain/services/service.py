from decimal import ROUND_HALF_UP, Decimal
from typing import List
from collections import defaultdict

from infrastructure.utils.calculos import calcular_z_score

from domain.entities.entities import ComponenteCAMEL
from domain.entities.entities import CategoriaIndicadores
from domain.entities.entities import IndicadorFinancieroPeriodoValor
from domain.entities.entities import EntidadFinanciera

from domain.interpretaciones.utils import obtener_interpretacion_componente, obtener_interpretacion_indicador
from infrastructure.repositories.repository import Repository


# Tramos por indicador según metodología SEPS (puedes ampliar esta base)
TRAMOS_INDICADORES = {
    "C1": [  # SUFICIENCIA PATRIMONIAL
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.50"), Decimal("0.2")),
        (Decimal("1.00"), Decimal("0.6")),
        (Decimal("1.50"), Decimal("0.9")),
        (Decimal("2.00"), Decimal("1.0")),
    ],
    "C2": [
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.30"), Decimal("0.3")),
        (Decimal("0.60"), Decimal("0.7")),
        (Decimal("0.90"), Decimal("0.9")),
        (Decimal("1.10"), Decimal("1.0")),
    ],
    "C3": [
        (Decimal("1.00"), Decimal("0.0")),
        (Decimal("0.60"), Decimal("0.3")),
        (Decimal("0.30"), Decimal("0.7")),
        (Decimal("0.10"), Decimal("0.9")),
        (Decimal("0.00"), Decimal("1.0")),
    ],
    "C4": [
        (Decimal("1.00"), Decimal("0.0")),
        (Decimal("0.60"), Decimal("0.3")),
        (Decimal("0.30"), Decimal("0.7")),
        (Decimal("0.10"), Decimal("0.9")),
        (Decimal("0.00"), Decimal("1.0")),
    ],
    "A1": [
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.40"), Decimal("0.3")),
        (Decimal("0.60"), Decimal("0.6")),
        (Decimal("0.80"), Decimal("0.9")),
        (Decimal("1.00"), Decimal("1.0")),
    ],
    "A2": [
        (Decimal("0.20"), Decimal("0.0")),
        (Decimal("0.10"), Decimal("0.3")),
        (Decimal("0.07"), Decimal("0.6")),
        (Decimal("0.05"), Decimal("0.8")),
        (Decimal("0.03"), Decimal("1.0")),
    ],
    "A3": [
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.50"), Decimal("0.3")),
        (Decimal("1.00"), Decimal("0.7")),
        (Decimal("1.50"), Decimal("0.9")),
        (Decimal("2.00"), Decimal("1.0")),
    ],
    "A4": [
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.20"), Decimal("0.3")),
        (Decimal("0.40"), Decimal("0.6")),
        (Decimal("0.60"), Decimal("0.9")),
        (Decimal("0.80"), Decimal("1.0")),
    ],
    "M1": [  # EFICIENCIA OPERATIVA
        (Decimal("1.50"), Decimal("0.0")),
        (Decimal("1.20"), Decimal("0.3")),
        (Decimal("0.90"), Decimal("0.6")),
        (Decimal("0.60"), Decimal("0.9")),
        (Decimal("0.30"), Decimal("1.0")),
    ],
    "M2": [  # GRADO DE ABSORCIÓN DEL MARGEN FINANCIERO NETO
        (Decimal("1.50"), Decimal("0.0")),
        (Decimal("1.10"), Decimal("0.3")),
        (Decimal("0.90"), Decimal("0.6")),
        (Decimal("0.70"), Decimal("0.9")),
        (Decimal("0.50"), Decimal("1.0")),
    ],
    "M3": [  # EFICIENCIA ADMINISTRATIVA DE PERSONAL
        (Decimal("1.50"), Decimal("0.0")),
        (Decimal("1.00"), Decimal("0.3")),
        (Decimal("0.80"), Decimal("0.6")),
        (Decimal("0.60"), Decimal("0.9")),
        (Decimal("0.40"), Decimal("1.0")),
    ],
    "M4": [  # COBERTURA DE PASIVOS CON COSTO
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.30"), Decimal("0.3")),
        (Decimal("0.60"), Decimal("0.6")),
        (Decimal("0.90"), Decimal("0.9")),
        (Decimal("1.20"), Decimal("1.0")),
    ],
    "R1": [  # ROE
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.04"), Decimal("0.3")),
        (Decimal("0.08"), Decimal("0.6")),
        (Decimal("0.12"), Decimal("0.9")),
        (Decimal("0.16"), Decimal("1.0")),
    ],
    "R2": [  # ROA
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.02"), Decimal("0.3")),
        (Decimal("0.04"), Decimal("0.6")),
        (Decimal("0.06"), Decimal("0.9")),
        (Decimal("0.08"), Decimal("1.0")),
    ],
    "R3": [  # ROE DE INTERMEDIACIÓN
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.03"), Decimal("0.3")),
        (Decimal("0.06"), Decimal("0.6")),
        (Decimal("0.09"), Decimal("0.9")),
        (Decimal("0.12"), Decimal("1.0")),
    ],
    "R4": [  # INTERMEDIACION FINANCIERA
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.15"), Decimal("0.3")),
        (Decimal("0.30"), Decimal("0.6")),
        (Decimal("0.45"), Decimal("0.9")),
        (Decimal("0.60"), Decimal("1.0")),
    ],
    "L1": [  # LIQUIDEZ
        (Decimal("0.00"), Decimal("0.0")),
        (Decimal("0.25"), Decimal("0.3")),
        (Decimal("0.50"), Decimal("0.6")),
        (Decimal("0.75"), Decimal("0.9")),
        (Decimal("1.00"), Decimal("1.0")),
    ],
}

def escalar_por_tramos(valor: Decimal, tramos: list[tuple[Decimal, Decimal]]) -> Decimal:
    for i in range(1, len(tramos)):
        x0, y0 = tramos[i - 1]
        x1, y1 = tramos[i]

        if x0 <= valor <= x1:
            if x1 == x0:
                return y1  # evitar división por cero
            return y0 + ((valor - x0) / (x1 - x0)) * (y1 - y0)

    if valor < tramos[0][0]:
        return tramos[0][1]
    return tramos[-1][1]


def z_score_a_calificacion_camels(z_score: float) -> int:
    """
    Convierte un valor z-score en una calificación CAMELS del 1 (Excelente) al 5 (Deficiente).

    Parámetros:
    - z_score (float): valor z-score ya ajustado (positivo si mejor, negativo si peor)

    Retorna:
    - int: calificación CAMELS (1 a 5)
    """
    if z_score >= 1.5:
        return 1 # 1 (Excelente)
    elif z_score >= 0.5:
        return 2 # 2 (Buena) 
    elif z_score >= -0.5:
        return 3 # 3 (Regular)
    elif z_score >= -1.5:
        return 4 # 4 (Débil)
    else:
        return 5 # 5 (Deficiente)

def obtener_estado_calificacion_camels(calificacion: int) -> str:
    estados = {
        1: "Excelente",
        2: "Bueno",
        3: "Aceptable",
        4: "Débil",
        5: "Deficiente",
    }
    return estados.get(calificacion, "Desconocido")

def obtener_calificacion_camels(valor_estandarizado: Decimal) -> int:
    # Redondear el promedio ponderado a entero
    return int(valor_estandarizado.to_integral_value(rounding=ROUND_HALF_UP))

def obtener_componentes_camels(entidad: EntidadFinanciera, mes: int, anio: int, repo: Repository) -> List[ComponenteCAMEL]:
    metodo = repo.obtener_metodo_camels()
    componentes = []

    for categoria in metodo.categorias.all():
        # Indicadores del Método CAMELS
        indicadores_categoria = repo.obtener_indicadores_categoria(metodo, categoria)

        total_ponderado = Decimal("0")
        total_peso = Decimal("0")
        indicadores_resultado = []

        for item in indicadores_categoria:
            indicador = item.indicador
            print(f"Indicador : {indicador.nombre} ({item.codigo})")
            try:
                # Obtener valor mensual del indicador (en porcentaje)
                entidad_id = entidad.id
                valor_obj = repo.obtener_valor_indicador(indicador, entidad_id, mes, anio)
                valor_mensual = Decimal(valor_obj.valor)
                print(f"Valor Mensual(x): {valor_mensual}")

                # Si el valor es porcentual, convertir a su representación decimal (ej. 125.23% -> 1.2523)
                #if indicador.es_porcentaje:
                #    valor_mensual = valor_mensual / Decimal("100")

                # Obtener media y desviación estándar del historial trimestral Global del Segmento
                segmento = entidad.segmento
                estadistica = repo.obtener_historicos_indicador(indicador, mes, anio, segmento)
                media = float(estadistica.media)
                desviacion = float(estadistica.desviacion)
                mejor_si_sube = item.indicador
                print(f"Z = (x − μ) / σ =  ({valor_mensual} - {media}) / {desviacion} sube-mejor: {mejor_si_sube}")
                
                # Calcular el Z-score
                z_score = calcular_z_score(valor_mensual, media, desviacion, mejor_si_sube)
                print(f"Z = {z_score}")

                # Convertir Z-score a calificación CAMELS (1 a 5)
                calificacion_indicador = z_score_a_calificacion_camels(z_score)
                print(f"Calificacion CAMEL = {calificacion_indicador}")

                # Obtener la ponderación del indicador
                ponderacion = repo.obtener_ponderacion_indicador(indicador, anio).peso
                print(f"Ponderacion = {ponderacion}")

                # Calcular valor ponderado del indicador
                indicador_ponderado = calificacion_indicador * ponderacion
                print(f"Ponderado = ({calificacion_indicador}) * ({ponderacion}) = {indicador_ponderado}")

                # Acumular los totales para ponderación
                total_ponderado += indicador_ponderado
                total_peso += ponderacion

                # Registrar el resultado individual del indicador
                indicadores_resultado.append(IndicadorFinancieroPeriodoValor(
                    nombre=indicador.nombre,
                    valor=valor_mensual,
                ))

            except Exception as e:
                print(f"Error: {e}")
                continue  # Podría registrarse como error u omitir el indicador sin afectar el cálculo global

        if total_peso == 0:
            continue  # Evita división por cero si no hubo indicadores válidos

        # Calcular valor estandarizado del componente (promedio ponderado de las calificaciones)
        valor_estandarizado = total_ponderado / total_peso

        # Obtener calificación final del componente (redondear valor estandarizado)
        calificacion = obtener_calificacion_camels(valor_estandarizado)

        # Obtener descripción del estado CAMELS (ej. Excelente, Bueno, Regular)
        estado = obtener_estado_calificacion_camels(calificacion)

        # Obtener interpretación específica del componente
        codigo_componente = categoria.nombre[0]
        interpretacion = obtener_interpretacion_componente(codigo_componente, calificacion)

        # Crear objeto del componente CAMEL con todos los datos
        componentes.append(ComponenteCAMEL(
            nombre_corto=categoria.nombre_corto,
            nombre=categoria.nombre,
            calificacion=calificacion,
            valor_estandarizado=valor_estandarizado.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP),
            estado=estado,
            interpretacion=interpretacion,
            indicadores=indicadores_resultado
        ))

    return componentes


def obtener_componentes_camels_old(entidad, mes, anio, repo: Repository) -> List[ComponenteCAMEL]:
    metodo = repo.obtener_metodo_camels()
    componentes = []

    for categoria in metodo.categorias.all():
        indicadores_categoria = repo.obtener_indicadores_categoria(metodo, categoria)

        total_ponderado = Decimal("0")
        total_peso = Decimal("0")
        indicadores_resultado = []

        for item in indicadores_categoria:
            indicador = item.indicador
            try:
                valor_obj = repo.obtener_valor_indicador(indicador, entidad.id, mes, anio)
                valor_mensual_indicador = Decimal(valor_obj.valor) # en porcentaje 125.23 => 125.23%
            except Exception:
                continue  # O puedes registrar un valor por defecto

            estadistica = repo.obtener_historicos_indicador(indicador, mes, anio)
            desviacion = estadistica.desviacion
            media = estadistica.media
            mejor_si_sube = item.mejor_si_sube
            z = zscore(valor_mensual_indicador, media, desviacion, mejor_si_sube) # Normalización (z-score)
            z_calif_camels = z_score_a_calificacion_camels(z) # Se califica la normalización
            ponderacion_indicador = repo.obtener_ponderacion_indicador(indicador, anio) # ponderación del indicador
            indicador_ponderado = z_calif_camels * ponderacion_indicador.peso
            
            total_ponderado += indicador_ponderado
            total_peso += ponderacion_indicador.peso

            indicadores_resultado.append(IndicadorFinancieroPeriodoValor(
                nombre=indicador.nombre,
                valor=valor_mensual_indicador,
            ))

        if total_peso == 0:
            continue  # Evita división por cero

        # Analiza este bloque si es correcto sgún los pasos
        valor_estandarizado = total_ponderado #<--  #total_ponderado / total_peso
        calificacion = obtener_calificacion_camels(valor_estandarizado) # <-- crea método, este es un ejemplo el metodo para calificar el camels completo
        estado = obtener_estado_calificacion_camels(calificacion) #<-- Crea metodo, es un
        codigo = categoria.nombre[0]
        interpretacion_componente = obtener_interpretacion_componente(codigo, calificacion)

        componentes.append(ComponenteCAMEL(
            nombre_corto=categoria.nombre_corto,
            nombre=categoria.nombre,
            calificacion=calificacion,
            valor_estandarizado=valor_estandarizado,
            estado=estado,
            interpretacion=interpretacion_componente,
            indicadores=indicadores_resultado
        ))

    return componentes


def obtener_calificacion_camels_old(y: Decimal) -> int:
    if y >= Decimal("0.9"):
        return 1
    elif y >= Decimal("0.7"):
        return 2
    elif y >= Decimal("0.5"):
        return 3
    elif y >= Decimal("0.3"):
        return 4
    else:
        return 5
    

def obtener_estado_calificacion_camels(calificacion: int) -> str:
    ESTADOS_CAMELS = {
        1: "Excelente",
        2: "Buena",
        3: "Regular",
        4: "Débil",
        5: "Deficiente"
    }

    return ESTADOS_CAMELS[calificacion]
    

def calcular_camels_y_riesgo(componentes: List[ComponenteCAMEL]) -> tuple[float, int, str, str]:
    # Guaman (2022), “Evaluación Financiera de Cooperativas en Ecuador mediante CAMEL y ACP”
    # C (Capital): 20%
    # A (Calidad de Activos): 20%
    # M (Gestión): 25%
    # E (Rentabilidad): 20%
    # L (Liquidez): 15%
    
    PESOS_COMPONENTES_CAMELS = {
        "C": Decimal("0.20"), 
        "A": Decimal("0.20"),
        "M": Decimal("0.25"),
        "E": Decimal("0.20"),
        "L": Decimal("0.15")
    }
    
    # SEPS(2021), EVALUACIÓN DE LA SALUD FINANCIERA DE LOS SEGMENTOS DEL SECTOR FINANCIERO
    #PESOS_COMPONENTES_CAMELS = {
    #    "C": Decimal("0.207"),
    #    "A": Decimal("0.186"),
    #    "M": Decimal("0.237"),
    #    "E": Decimal("0.239"),
    #    "L": Decimal("0.130")
    #}

    total = Decimal("0.0")
    for componente in componentes:
        letra = componente.nombre[0].upper()
        peso = PESOS_COMPONENTES_CAMELS.get(letra, Decimal("0"))
        total += componente.valor_estandarizado * peso
        print(f"{letra} : ({peso})({componente.valor_estandarizado}) + " )

    valor_camels_final = float(total)
    calificacion_riesgo = obtener_calificacion_riesgo(valor_camels_final)
    calificacion_camels = obtener_calificacion_camels(Decimal(valor_camels_final))  # aún puedes redondear visualmente luego
    estado_nombre = obtener_estado_calificacion_camels(calificacion_camels)

    resultado = {
        'valor_camels_final': valor_camels_final,
        'calificacion_camels_final': calificacion_camels, 
        'estado_camels_final': estado_nombre, 
        'calificacion_riesgo': calificacion_riesgo
    }
    
    return resultado



def obtener_calificacion_riesgo(valor_camel: float) -> str:
    
    if valor_camel <= 1.0: return "AAA"
    elif valor_camel <= 1.5: return "AA+"
    elif valor_camel <= 2.0: return "AA"
    elif valor_camel <= 2.5: return "AA−"
    elif valor_camel <= 3.0: return "A+"
    elif valor_camel <= 3.2: return "A"
    elif valor_camel <= 3.4: return "A−"
    elif valor_camel <= 3.6: return "BBB+"
    elif valor_camel <= 3.8: return "BBB"
    elif valor_camel <= 4.0: return "BBB−"
    elif valor_camel <= 4.2: return "BB+"
    elif valor_camel <= 4.4: return "BB"
    elif valor_camel <= 4.6: return "BB−"
    elif valor_camel <= 4.7: return "B+"
    elif valor_camel <= 4.8: return "B"
    elif valor_camel <= 4.9: return "B−"
    elif valor_camel <= 5.0: return "C"
    else: return "D"  # valores fuera de escala, o E si deseas una categoría final más baja



def obtener_indicadores_seps_por_periodo(entidad_id: int, mes: int, anio: int, repo: Repository) -> List[CategoriaIndicadores]:
    """
    Recupera los indicadores financieros de una entidad agrupados por categoría para un mes y año específico.
    """
    valores = repo.obtener_valores_indice_por_entidad_periodo(entidad_id, mes, anio)
    agrupado = defaultdict(list)

    for valor in valores:
        indicador = valor.indicador
        categoria_nombre = indicador.categoria.nombre if indicador.categoria else "Sin categoría"

        indicador_entity = IndicadorFinancieroPeriodoValor(
            nombre=indicador.nombre,
            valor=float(valor.valor),
        )

        agrupado[categoria_nombre].append(indicador_entity)

    resultado = []
    for categoria, indicadores in agrupado.items():
        resultado.append(CategoriaIndicadores(categoria=categoria, indicadores=indicadores))

    return resultado