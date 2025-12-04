from typing import Dict
from apps.core.models import EntidadFinanciera as EntidadFinancieraModel
from apps.core.models import UmbralIndicador as UmbralIndicadorModel 
# from apps.core.models import CategoriaMetodoAnalisis as CategoriaMetodoAnalisisModel

from domain.entities.entities import EntidadFinanciera as EntidadFinancieraEntity
from domain.entities.entities import ResumenMetricasEntidad as ResumenMetricasEntidadEntity
from domain.interpretaciones.utils import obtener_interpretacion_componente

from infrastructure.repositories.repository import Repository
from domain.services.service import obtener_componentes_camels
from domain.services.service import obtener_indicadores_seps_por_periodo
from domain.services.service import calcular_camels_y_riesgo

from decimal import Decimal

from infrastructure.utils.tiempo import medir_tiempo


# def listar_entidades_old(mes=None, anio=None):
#     repo = Repository()
#     entidades_list = []
    
#     entidades = repo.obtener_entidades()
#     for e in entidades:
#         indicadores = repo.obtener_indicadores_resumen_entidad(e, mes, anio)
#         entidad = EntidadFinancieraEntity.from_django(e, indicadores=indicadores)
#         entidades_list.append(entidad)
#     return entidades_list

@medir_tiempo("listar_entidades")
def listar_entidades(mes=None, anio=None):
    repo = Repository()
    entidades = repo.obtener_entidades()
    indicadores_por_entidad = repo.obtener_indicadores_resumen_entidad(entidades, mes, anio)

    entidades_list = []
    for e in entidades:
        entidad_id = e.id
        indicadores = indicadores_por_entidad.get(entidad_id, {})
        riesgo = repo.riesgo_por_entidad(entidad_id)
        entidad = EntidadFinancieraEntity.from_django(e, indicadores=indicadores, riesgo=riesgo)
        entidades_list.append(entidad)

    return entidades_list


def obtener_entidad_por_id(entidad_id):
    modelo = EntidadFinancieraModel.objects.get(pk=entidad_id)
    return EntidadFinancieraEntity.from_django(modelo)

    
def interpretar_calificacion_x_componente(nombre_componente, salud_financiera: Decimal, calificacion: int) -> str:
    porcentaje = f"{salud_financiera:.2f}%"
    CAMELS_MAP = {
        "Capital": "C",
        "Calidad": "A",
        "Gestión": "M",
        "Rentabilidad": "E",
        "Liquidez": "L",
        "Sensibilidad": "S",
    }

    letra_componente = CAMELS_MAP.get(nombre_componente, None)
    estado_componente = UmbralIndicadorModel.get_calificacion_display(calificacion)  # Devuelve 'Regular'


    textos = {
        "C": {
            "Excelente": f"La entidad demuestra una **excelente** capacidad de capitalización, con una salud financiera del **{porcentaje}**. Esto refleja una sólida estructura patrimonial y adecuada cobertura ante riesgos financieros.",
            "Buena": f"La suficiencia de capital es **buena**, con una salud financiera de **{porcentaje}**. La entidad mantiene niveles aceptables de respaldo patrimonial.",
            "Regular": f"La cobertura de capital es **regular**, con una salud del **{porcentaje}**. Si bien se mantienen los mínimos requeridos, se recomienda fortalecer su base patrimonial.",
            "Débil": f"La capacidad de capitalización es **débil**, con un porcentaje de salud financiera del **{porcentaje}**. Existe riesgo ante pérdidas imprevistas.",
            "Deficiente": f"La entidad presenta una **deficiente** suficiencia de capital, con una salud financiera del **{porcentaje}**. Es urgente fortalecer su posición patrimonial."
        },
        "A": {
            "Excelente": f"La calidad de activos es **excelente**, con una salud del **{porcentaje}**. Los niveles de cartera improductiva son muy bajos y bien cubiertos.",
            "Buena": f"La calidad de activos es **buena**, reflejando una salud financiera de **{porcentaje}**. Se mantienen niveles controlados de morosidad y cobertura.",
            "Regular": f"La calidad de activos es **regular**, con una salud del **{porcentaje}**. Se requiere seguimiento a la cartera riesgosa.",
            "Débil": f"La calidad de activos es **débil**, alcanzando solo **{porcentaje}** de salud financiera. La cartera improductiva compromete la estabilidad.",
            "Deficiente": f"La entidad presenta una calidad de activos **deficiente**, con una salud del **{porcentaje}**. Se observan altos niveles de morosidad no gestionada."
        },
        "M": {
            "Excelente": f"La gestión administrativa es **excelente**, con una eficiencia del **{porcentaje}**. Los gastos operativos están controlados y la estructura organizacional es efectiva.",
            "Buena": f"La gestión es **buena**, mostrando una salud financiera del **{porcentaje}**. Hay eficiencia operativa, aunque con espacio para mejoras.",
            "Regular": f"La gestión es **regular**, con una eficiencia del **{porcentaje}**. Existen oportunidades de optimización en costos y procesos.",
            "Débil": f"La gestión es **débil**, evidenciada por una salud del **{porcentaje}**. Los gastos operativos afectan la rentabilidad.",
            "Deficiente": f"La entidad presenta una gestión **deficiente**, con una salud del **{porcentaje}**. Se requiere una reestructuración operativa urgente."
        },
        "E": {
            "Excelente": f"La rentabilidad de la entidad es **excelente**, con una salud del **{porcentaje}**. Genera utilidades consistentes y sostenibles.",
            "Buena": f"La rentabilidad es **buena**, reflejando una salud financiera del **{porcentaje}**. La entidad es capaz de generar valor con eficiencia.",
            "Regular": f"La rentabilidad es **regular**, con una salud del **{porcentaje}**. Aunque hay ingresos positivos, se deben optimizar márgenes.",
            "Débil": f"La rentabilidad es **débil**, alcanzando una salud financiera del **{porcentaje}**. Se registran utilidades marginales o inestables.",
            "Deficiente": f"La rentabilidad es **deficiente**, con una salud del **{porcentaje}**. La entidad genera pérdidas que afectan su sostenibilidad."
        },
        "L": {
            "Excelente": f"La liquidez es **excelente**, con una salud del **{porcentaje}**. La entidad cuenta con amplios recursos para cumplir sus obligaciones a corto plazo.",
            "Buena": f"La liquidez es **buena**, reflejando una salud del **{porcentaje}**. Se cubren adecuadamente los pasivos exigibles.",
            "Regular": f"La liquidez es **regular**, con una salud del **{porcentaje}**. Aunque cumple con las exigencias, se recomienda monitorear flujos de efectivo.",
            "Débil": f"La liquidez es **débil**, evidenciada por una salud financiera del **{porcentaje}**. Hay riesgo de incumplimiento a corto plazo.",
            "Deficiente": f"La entidad presenta una liquidez **deficiente**, con una salud del **{porcentaje}**. Existe una alta probabilidad de iliquidez inmediata."
        },
        "S": {
            "Excelente": f"La sensibilidad al riesgo es **excelente**, con una salud del **{porcentaje}**. La exposición a riesgos de mercado está bien controlada.",
            "Buena": f"La sensibilidad al riesgo es **buena**, con una salud del **{porcentaje}**. La entidad presenta una adecuada gestión de sensibilidad.",
            "Regular": f"La sensibilidad al riesgo es **regular**, reflejando una salud del **{porcentaje}**. Se recomienda revisar políticas de exposición a tasas o monedas.",
            "Débil": f"La sensibilidad al riesgo es **débil**, con una salud del **{porcentaje}**. Cambios de mercado pueden afectar significativamente sus resultados.",
            "Deficiente": f"La entidad tiene una sensibilidad al riesgo **deficiente**, con una salud del **{porcentaje}**. Está altamente expuesta a shocks financieros o externos."
        }
    }

    return textos.get(letra_componente, {}).get(estado_componente, f"Componente {nombre_componente}: Salud financiera {salud_financiera:.2f}%, estado {estado_componente}.")


def generar_conclusion_inversion(camels: Dict[str, int], riesgo: int) -> str:
    HORIZONTES = {
        'corto plazo': 'hasta 12 meses',
        'mediano plazo': 'entre 1 y 3 años',
        'largo plazo': 'más de 3 años',
    }

    PERFILES = ['conservador', 'moderado', 'arriesgado']

    partes = []

    # 1. Salud financiera general
    promedio = sum(camels.values()) / len(camels)
    estado = UmbralIndicadorModel.get_calificacion_display(round(promedio))
    partes.append(f"La entidad muestra una salud financiera **{estado.lower()}**, lo que indica un desempeño aceptable, aunque con ciertos aspectos por reforzar.\n")

    fuertes = [k for k, v in camels.items() if v <= 2]
    debiles = [k for k, v in camels.items() if v >= 4]

    if fuertes:
        partes.append(f"✅ **Fortalezas**: se destaca en **{', '.join(fuertes)}**.")
    if debiles:
        partes.append(f"⚠️ **Aspectos a mejorar**: se observan señales de debilidad en **{', '.join(debiles)}**.")

    partes.append("")

    # 2. Evaluación del riesgo
    riesgo_map = {
        1: "muy bajo",
        2: "bajo",
        3: "moderado",
        4: "alto",
        5: "muy alto"
    }
    riesgo_texto = riesgo_map.get(riesgo, "desconocido")
    partes.append(f"El nivel de riesgo financiero se considera **{riesgo_texto}**. Esto implica una exposición que puede variar en aceptabilidad según el tipo de inversionista.\n")

    # 3. Recomendaciones de inversión
    partes.append("¿Es conveniente invertir? Dependerá del perfil del inversionista y del plazo estimado. Aquí algunas sugerencias adaptadas:\n")

    for perfil in PERFILES:
        recomendaciones = []
        for horizonte, periodo in HORIZONTES.items():
            if promedio <= 2.5 and riesgo <= 2:
                recomendaciones.append(f"**{horizonte} ({periodo}):** Es apto")
            elif promedio <= 3.5 and riesgo <= 3:
                if perfil in ['moderado', 'arriesgado']:
                    recomendaciones.append(f"**{horizonte} ({periodo}):** Podría considerarse viable, aunque se recomienda un análisis más detallado.")
            elif promedio <= 4 and riesgo <= 4:
                if perfil == 'arriesgado' and horizonte != 'corto plazo':
                    recomendaciones.append(f"{horizonte} ({periodo}):** Es una opción riesgosa; requiere monitoreo constante.")
        
        if recomendaciones:
            titulo_emoji = "🛡️" if perfil == "conservador" else "👤"
            partes.append(f"#### {titulo_emoji} Perfil {perfil.capitalize()}\n" + "\n".join(f"- {rec}" for rec in recomendaciones) + "\n")

    partes.append("> 📝 *Este análisis se basa en indicadores técnicos y datos financieros. No reemplaza una asesoría personalizada, pero sirve como guía objetiva para tomar decisiones informadas.*")

    return "\n".join(partes)


def obtener_metricas_entidad(entidad_id: int, mes: int, anio: int) -> ResumenMetricasEntidadEntity:
    
    repo = Repository()
    
    # Obtener información de la entidad financiera
    entidad = obtener_entidad_por_id(entidad_id)
 
    # Indicadores CAMELS (usando repositorio)    
    componentes_camel = obtener_componentes_camels(entidad, mes, anio, repo)

    # Indicadores generales SEPS
    componentes_seps = obtener_indicadores_seps_por_periodo(entidad_id, mes, anio, repo)

    # Calcular el Riesgo final
    resultado = calcular_camels_y_riesgo(componentes_camel)
    
    valor_camels_final = resultado['valor_camels_final']
    calificacion = resultado['calificacion_camels_final'] 
    estado = resultado['estado_camels_final'] 
    riesgo = resultado['calificacion_riesgo']

    return ResumenMetricasEntidadEntity(
        entidad=entidad,
        puntaje_general=valor_camels_final,
        calificacion=calificacion,
        estado=estado,
        riesgo=riesgo,
        componentes_camel=componentes_camel,
        componentes_seps=componentes_seps
    )