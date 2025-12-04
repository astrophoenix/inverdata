import sys, os
import django

ruta = os.path.realpath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.append(ruta)
# Configurar el entorno de Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "inverdata.settings")
django.setup()

from django.db.models import Q
from django.db import transaction

from apps.core.models import IndicadorFinanciero, UmbralIndicador, MetodoAnalisis

# Ejecutar script
# 1. Ubicarse en directorio de script
# 2. python registrar_umbrales.py

# Definir umbrales por indicador
INDICADORES_UMBRALES = [
    # C – Capital
    {
        "nombre_formula": "( PATRIMONIO + RESULTADOS ) / ACTIVOS INMOVILIZADOS",
        "umbrales": [
            {"limite_inferior": 150, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "La institución posee una capacidad patrimonial ampliamente superior a sus activos inmovilizados, lo que refleja una excelente estructura financiera."},
            {"limite_inferior": 100, "limite_superior": 150, "calificacion": UmbralIndicador.BUENA, "descripcion": "La institución está bien capitalizada en relación con sus activos inmovilizados, presentando solidez financiera."},
            {"limite_inferior": 50, "limite_superior": 100, "calificacion": UmbralIndicador.REGULAR, "descripcion": "El respaldo patrimonial ante activos inmovilizados es adecuado, pero puede requerir seguimiento."},
            {"limite_inferior": 0, "limite_superior": 50, "calificacion": UmbralIndicador.DEBIL, "descripcion": "El nivel patrimonial es bajo frente a los activos inmovilizados, lo que puede representar un riesgo financiero."},
            {"limite_superior": 0, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "La entidad no cuenta con respaldo patrimonial suficiente frente a sus activos inmovilizados, indicando alta vulnerabilidad."}
        ]
    },
    {
        "nombre_formula": "INDICE DE CAPITALIZACION NETO: FK / FI",
        "umbrales": [
            {"limite_inferior": 20, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Excelente capitalización ajustada por el riesgo de activos improductivos, garantiza resiliencia ante pérdidas."},
            {"limite_inferior": 15, "limite_superior": 20, "calificacion": UmbralIndicador.BUENA, "descripcion": "Buena posición de capital frente al ajuste por improductividad de activos."},
            {"limite_inferior": 10, "limite_superior": 15, "calificacion": UmbralIndicador.REGULAR, "descripcion": "Nivel de capitalización moderado, es recomendable su monitoreo."},
            {"limite_inferior": 5, "limite_superior": 10, "calificacion": UmbralIndicador.DEBIL, "descripcion": "Riesgo financiero elevado debido a baja cobertura de capital ajustado."},
            {"limite_superior": 5, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Insuficiencia crítica de capital frente al riesgo de activos improductivos."}
        ]
    },
    {
        "nombre_formula": "FK = (PATRIMONIO + RESULTADOS - INGRESOS EXTRAORDINARIOS) / ACTIVOS TOTALES",
        "umbrales": [
            {"limite_inferior": 30, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Alta proporción de capital propio real en relación con los activos, muestra fortaleza financiera sostenible."},
            {"limite_inferior": 20, "limite_superior": 30, "calificacion": UmbralIndicador.BUENA, "descripcion": "Buen respaldo patrimonial neto, descontando ingresos extraordinarios."},
            {"limite_inferior": 10, "limite_superior": 20, "calificacion": UmbralIndicador.REGULAR, "descripcion": "Nivel aceptable de capital ajustado, pero con margen de mejora."},
            {"limite_inferior": 5, "limite_superior": 10, "calificacion": UmbralIndicador.DEBIL, "descripcion": "Escaso respaldo patrimonial ajustado, propenso a vulnerabilidades."},
            {"limite_superior": 5, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Grave debilidad patrimonial, alto riesgo en caso de crisis financiera."}
        ]
    },
    {
        "nombre_formula": "CARTERA IMPRODUCTIVA / PATRIMONIO (DIC)",
        "umbrales": [
            {"limite_superior": 10, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Mínima exposición patrimonial a riesgos por cartera improductiva, alto nivel de salud financiera."},
            {"limite_inferior": 10, "limite_superior": 20, "calificacion": UmbralIndicador.BUENA, "descripcion": "Exposición patrimonial controlada frente a cartera improductiva."},
            {"limite_inferior": 20, "limite_superior": 30, "calificacion": UmbralIndicador.REGULAR, "descripcion": "Nivel moderado de exposición patrimonial que requiere atención periódica."},
            {"limite_inferior": 30, "limite_superior": 40, "calificacion": UmbralIndicador.DEBIL, "descripcion": "Alta proporción de cartera improductiva respecto al patrimonio, lo que puede afectar la sostenibilidad."},
            {"limite_inferior": 40, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Exposición crítica a cartera improductiva que compromete el patrimonio institucional."}
        ]
    },
    {
        "nombre_formula": "CARTERA IMPRODUCTIVA DESCUBIERTA / (PATRIMONIO + RESULTADOS)",
        "umbrales": [
            {"limite_superior": 2, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "La cartera riesgosa está plenamente cubierta con recursos propios, lo que reduce riesgos de pérdida."},
            {"limite_inferior": 2, "limite_superior": 5, "calificacion": UmbralIndicador.BUENA, "descripcion": "Cobertura adecuada de riesgos de cartera con patrimonio y utilidades."},
            {"limite_inferior": 5, "limite_superior": 10, "calificacion": UmbralIndicador.REGULAR, "descripcion": "Cobertura parcial que puede requerir fortalecimiento."},
            {"limite_inferior": 10, "limite_superior": 20, "calificacion": UmbralIndicador.DEBIL, "descripcion": "Importante proporción de cartera riesgosa sin respaldo suficiente."},
            {"limite_inferior": 20, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Riesgo crítico por falta de respaldo patrimonial ante cartera improductiva."}
        ]
    },
    # A – Calidad de Activos
    {
        "nombre_formula": "ACTIVOS IMPRODUCTIVOS NETOS / TOTAL ACTIVOS",
        "umbrales": [
            {"limite_inferior": 0,"limite_superior": 5,"calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Proporción muy baja de activos que no generan ingresos, excelente eficiencia en uso de activos."},
            {"limite_inferior": 5,"limite_superior": 10,"calificacion": UmbralIndicador.BUENA, "descripcion": "Buena gestión de activos improductivos, aunque hay margen para mejorar."},
            {"limite_inferior": 10,"limite_superior": 15,"calificacion": UmbralIndicador.REGULAR, "descripcion": "Nivel de activos improductivos moderado, se recomienda monitoreo."},
            {"limite_inferior": 15,"limite_superior": 20,"calificacion": UmbralIndicador.DEBIL, "descripcion": "Alta proporción de activos improductivos, puede afectar rentabilidad."},
            {"limite_superior": 20,"calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Excesiva cantidad de activos improductivos, refleja ineficiencia en la gestión financiera."}
        ]
    },
    {
        "nombre_formula": "ACTIVOS PRODUCTIVOS / TOTAL ACTIVOS",
        "umbrales": [
            {"limite_inferior": 90,"calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Altísima eficiencia en la colocación de activos que generan ingresos."},
            {"limite_inferior": 85,"limite_superior": 90,"calificacion": UmbralIndicador.BUENA, "descripcion": "Muy buena proporción de activos generadores de ingreso."},
            {"limite_inferior": 75,"limite_superior": 85,"calificacion": UmbralIndicador.REGULAR, "descripcion": "Nivel aceptable, pero se recomienda mejorar la productividad de los activos."},
            {"limite_inferior": 60,"limite_superior": 75,"calificacion": UmbralIndicador.DEBIL, "descripcion": "Proporción baja de activos productivos, potencial riesgo de rentabilidad."},
            {"limite_superior": 60,"calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Proporción muy baja de activos productivos, situación preocupante para la sostenibilidad financiera."}
        ]
    },
    {
        "nombre_formula": "ACTIVOS PRODUCTIVOS / PASIVOS CON COSTO",
        "umbrales": [
            {"limite_inferior": 130, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "La generación de activos supera ampliamente los costos financieros."},
            {"limite_inferior": 115, "limite_superior": 130, "calificacion": UmbralIndicador.BUENA, "descripcion": "Buena cobertura de los pasivos con activos rentables."},
            {"limite_inferior": 100, "limite_superior": 115, "calificacion": UmbralIndicador.REGULAR, "descripcion": "Cobertura aceptable, aunque se debe reforzar para mantener el margen."},
            { "limite_inferior": 85, "limite_superior": 100, "calificacion": UmbralIndicador.DEBIL,  "descripcion": "Insuficiente generación de activos frente a las obligaciones con costo."},
            {"limite_superior": 85,"calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Grave desequilibrio financiero, riesgo de incapacidad para cubrir obligaciones con activos generadores."}
        ]
    },
    {
        "nombre_formula": "MOROSIDAD DE LA CARTERA TOTAL",
        "umbrales": [
            {"limite_inferior": 0,"limite_superior": 3,"calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Índice de morosidad muy bajo, demuestra excelente calidad de cartera."},
            {"limite_inferior": 3,"limite_superior": 6,"calificacion": UmbralIndicador.BUENA, "descripcion": "Buena gestión del riesgo crediticio, aunque se puede mejorar."},
            {"limite_inferior": 6,"limite_superior": 9,"calificacion": UmbralIndicador.REGULAR, "descripcion": "Nivel moderado de morosidad, se recomienda atención."},
            {"limite_inferior": 9,"limite_superior": 12,"calificacion": UmbralIndicador.DEBIL, "descripcion": "Morosidad elevada, puede generar pérdidas importantes."},
            {"limite_superior": 12,"calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Alto nivel de cartera en mora, riesgo significativo para la sostenibilidad."}
        ]
    },
    {
        "nombre_formula": "COBERTURA DE LA CARTERA PROBLEMÁTICA",
        "umbrales": [
            {"limite_inferior": 100,"calificacion": UmbralIndicador.EXCELENTE, "descripcion": "La totalidad de los créditos en mora está debidamente provisionada."},
            {"limite_inferior": 85,"limite_superior": 100,"calificacion": UmbralIndicador.BUENA, "descripcion": "Buen nivel de provisiones para cubrir cartera riesgosa."},
            {"limite_inferior": 70, "limite_superior": 85,"calificacion": UmbralIndicador.REGULAR, "descripcion": "Cobertura aceptable, pero con margen de mejora."},
            {"limite_inferior": 50, "limite_superior": 70,"calificacion": UmbralIndicador.DEBIL, "descripcion": "Cobertura insuficiente ante una cartera problemática significativa."},
            {"limite_superior": 50, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Grave falta de provisiones frente a la cartera en mora, alto riesgo financiero."}
        ]
    },
    # M – Management (Gestión administrativa)
    {
        "nombre_formula": "GASTOS DE OPERACION  / MARGEN FINANCIERO",
        "umbrales": [
            {"limite_inferior": 0, "limite_superior": 70, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "La institución mantiene un excelente control sobre sus costos operativos en relación con los ingresos financieros."},
            {"limite_inferior": 70, "limite_superior": 85, "calificacion": UmbralIndicador.BUENA, "descripcion": "Los gastos operativos son adecuados en proporción al margen financiero, reflejando eficiencia."},
            {"limite_inferior": 85, "limite_superior": 100, "calificacion": UmbralIndicador.REGULAR, "descripcion": "La eficiencia operativa es aceptable, pero debe vigilarse para evitar deterioros."},
            {"limite_inferior": 100, "limite_superior": 115, "calificacion": UmbralIndicador.DEBIL, "descripcion": "Los gastos operativos superan el margen financiero, lo que compromete la rentabilidad."},
            {"limite_inferior": 115, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Alto nivel de ineficiencia operativa; la institución consume más de lo que genera en margen financiero."}
        ]
    },
    {
        "nombre_formula": "GASTOS DE OPERACION ESTIMADOS / TOTAL ACTIVO PROMEDIO",
        "umbrales": [
            {"limite_inferior": 0, "limite_superior": 4, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "La institución opera con una estructura de costos muy eficiente respecto al tamaño de sus activos."},
            {"limite_inferior": 4, "limite_superior": 6, "calificacion": UmbralIndicador.BUENA, "descripcion": "Estructura operativa bien contenida y ajustada al nivel de activos."},
            {"limite_inferior": 6, "limite_superior": 8, "calificacion": UmbralIndicador.REGULAR, "descripcion": "Los costos operativos son aceptables, pero pueden mejorarse para optimizar la gestión."},
            {"limite_inferior": 8, "limite_superior": 10, "calificacion": UmbralIndicador.DEBIL, "descripcion": "Los gastos son relativamente altos en comparación con los activos manejados."},
            {"limite_inferior": 10, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "La institución presenta un nivel de gastos operativos muy alto en relación a sus activos, comprometiendo su eficiencia."}
        ]
    },
    {
        "nombre_formula": "GASTOS DE PERSONAL ESTIMADOS / ACTIVO PROMEDIO",
        "umbrales": [
            {"limite_inferior": 0, "limite_superior": 1.5, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Muy buena gestión del recurso humano respecto al tamaño de la institución."},
            {"limite_inferior": 1.5, "limite_superior": 2.5, "calificacion": UmbralIndicador.BUENA, "descripcion": "Gastos de personal están en niveles saludables y controlados."},
            {"limite_inferior": 2.5, "limite_superior": 3.5, "calificacion": UmbralIndicador.REGULAR, "descripcion": "El gasto en personal es adecuado, pero puede optimizarse."},
            {"limite_inferior": 3.5, "limite_superior": 5, "calificacion": UmbralIndicador.DEBIL, "descripcion": "La proporción de gastos de personal es alta en relación al volumen de activos, lo que indica una estructura pesada."},
            {"limite_inferior": 5, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "El costo laboral está muy sobredimensionado respecto al tamaño de la institución, lo que genera ineficiencia."}
        ]
    },
    # E – Earnings (Rentabilidad)
    {
        "nombre_formula": "RESULTADOS DEL EJERCICIO / PATRIMONIO PROMEDIO",
        "umbrales": [
            {"limite_inferior": 15, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Rentabilidad sobresaliente del capital aportado, refleja una gestión eficiente y retorno atractivo para los socios."},
            {"limite_inferior": 10, "limite_superior": 15, "calificacion": UmbralIndicador.BUENA, "descripcion": "La institución genera buenos rendimientos sobre su patrimonio, con gestión rentable."},
            {"limite_inferior": 5, "limite_superior": 10, "calificacion": UmbralIndicador.REGULAR, "descripcion": "Rentabilidad moderada, puede mejorar la eficiencia o ingresos para aumentar el retorno al capital."},
            {"limite_inferior": 0, "limite_superior": 5, "calificacion": UmbralIndicador.DEBIL, "descripcion": "Margen de rentabilidad bajo, limitada capacidad para capitalizar o absorber pérdidas futuras."},
            {"limite_inferior": -100, "limite_superior": 0, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Pérdidas sobre el patrimonio; situación crítica que compromete la sostenibilidad."}
        ]
    },
    {
        "nombre_formula": "RESULTADOS DEL EJERCICIO / ACTIVO PROMEDIO",
        "umbrales": [
            {"limite_inferior": 3, "calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Excelente eficiencia para transformar activos en utilidades, muestra óptima gestión institucional."},
            {"limite_inferior": 2, "limite_superior": 3, "calificacion": UmbralIndicador.BUENA, "descripcion": "La rentabilidad respecto a los activos es buena y estable."},
            {"limite_inferior": 1, "limite_superior": 2, "calificacion": UmbralIndicador.REGULAR, "descripcion": "Rentabilidad razonable, aunque hay espacio para mejorar la productividad de los activos."},
            {"limite_inferior": 0, "limite_superior": 1, "calificacion": UmbralIndicador.DEBIL, "descripcion": "Rentabilidad baja; los activos no están generando retornos significativos."},
            {"limite_inferior": -100, "limite_superior": 0, "calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "La institución presenta pérdidas respecto a sus activos, situación crítica que amerita acciones correctivas."}
        ]
    },
    #L – Liquidity (Liquidez)
    {
        "nombre_formula": "FONDOS DISPONIBLES / TOTAL DEPOSITOS A CORTO PLAZO",
        "umbrales": [
            {"limite_inferior": 30,"calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Alto nivel de liquidez inmediata; la institución puede responder sin dificultad a retiros de depósitos o contingencias de corto plazo."},
            {"limite_inferior": 20,"limite_superior": 30,"calificacion": UmbralIndicador.BUENA, "descripcion": "Buena capacidad de cobertura de pasivos exigibles; se percibe una gestión prudente del efectivo."},
            {"limite_inferior": 10,"limite_superior": 20,"calificacion": UmbralIndicador.REGULAR, "descripcion": "Liquidez aceptable pero limitada; se sugiere monitorear los flujos de caja y evitar dependencia de financiamiento externo."},
            {"limite_inferior": 5,"limite_superior": 10,"calificacion": UmbralIndicador.DEBIL, "descripcion": "La institución enfrenta dificultades potenciales para cubrir obligaciones inmediatas; se requiere atención y ajustes en gestión de liquidez."},
            {"limite_inferior": 0,"limite_superior": 5,"calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Insuficiencia crítica de liquidez; alto riesgo de incumplimiento de obligaciones de corto plazo. Se recomienda intervención urgente."}
        ]
    },
    #S – Sensibilidad
    {
        "nombre_formula": "CARTERA BRUTA / (DEPOSITOS A LA VISTA + DEPOSITOS A PLAZO)",
        "umbrales": [
            {"limite_inferior": 110,"calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Excelente eficiencia en la colocación de recursos captados; la institución aprovecha bien sus fondos para generar ingresos."},
            {"limite_inferior": 100,"limite_superior": 110,"calificacion": UmbralIndicador.BUENA, "descripcion": "Buena proporción de cartera frente a depósitos, indica un balance adecuado entre captación y colocación de fondos."},
            {"limite_inferior": 90,"limite_superior": 100,"calificacion": UmbralIndicador.REGULAR, "descripcion": "Relación aceptable; la institución podría optimizar más la utilización de los fondos captados."},
            {"limite_inferior": 80,"limite_superior": 90,"calificacion": UmbralIndicador.DEBIL, "descripcion": "Baja colocación en cartera respecto a los depósitos; indica posible exceso de liquidez o baja actividad crediticia."},
            {"limite_inferior": 0,"limite_superior": 80,"calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Deficiente eficiencia en la colocación de recursos; alto nivel de fondos ociosos que limitan la rentabilidad y eficiencia operativa."}
        ]
    },
    {
        "nombre_formula": "MARGEN DE INTERMEDIACIÓN ESTIMADO / PATRIMONIO PROMEDIO",
        "umbrales": [
            {"limite_inferior": 5,"calificacion": UmbralIndicador.EXCELENTE, "descripcion": "Excelente capacidad de generar ingresos financieros netos; refleja una estructura de ingresos sólida y saludable."},
            {"limite_inferior": 3,"limite_superior": 5,"calificacion": UmbralIndicador.BUENA, "descripcion": "Buen margen financiero; la institución obtiene ingresos razonables en relación con su estructura financiera."},
            {"limite_inferior": 2,"limite_superior": 3,"calificacion": UmbralIndicador.REGULAR, "descripcion": "El margen de intermediación es moderado; hay espacio para mejorar la rentabilidad de sus operaciones crediticias y de inversión."},
            {"limite_inferior": 1,"limite_superior": 2,"calificacion": UmbralIndicador.DEBIL, "descripcion": "Margen reducido; puede estar influenciado por altos costos financieros o baja eficiencia en las operaciones."},
            {"limite_inferior": 0,"limite_superior": 1,"calificacion": UmbralIndicador.DEFICIENTE, "descripcion": "Margen extremadamente bajo; la institución corre riesgo de no cubrir sus costos operativos ni generar retorno suficiente."}
        ]
    }
]

@transaction.atomic
def registrar_umbral():
    print("Registra los umbrales de indicadores financieros")

    metodo = MetodoAnalisis.objects.get(nombre__iexact="CAMELS")

    for indicador_data in INDICADORES_UMBRALES:
        nombre_formula = indicador_data["nombre_formula"].strip()
        # Buscar o lanzar error si no existe el indicador
        indicador = IndicadorFinanciero.objects.filter(Q(nombre=nombre_formula) | Q(formula=nombre_formula)).first()

        if not indicador:
            print(f"⚠️ Indicador " + nombre_formula + " no encontrado en la BD.")
            continue
        else:
            for umbral_data in indicador_data["umbrales"]:
                limite_inferior = umbral_data.get("limite_inferior")
                limite_superior = umbral_data.get("limite_superior")
                calificacion = umbral_data["calificacion"]
                descripcion = umbral_data["descripcion"]
                
                # Intentar encontrar el umbral existente
                # Si el umbral existe solo modifica estado y descripción
                # Si el umbral no existe lo crea
                
                umbral, created = UmbralIndicador.objects.update_or_create(
                    indicador=indicador,
                    metodo_analisis=metodo,
                    limite_inferior=limite_inferior,
                    limite_superior=limite_superior,
                    defaults={
                              "calificacion": calificacion,
                              "descripcion": descripcion
                              }
                )
                
                if created:
                    print(f"🆕 Creado nuevo umbral para {nombre_formula}: {limite_inferior} - {limite_superior}")
                else:
                    print(f"🔄 Umbral actualizado para {nombre_formula}: {limite_inferior} - {limite_superior}")

    print("🎯 Proceso de registro de umbrales finalizado.")
        

# Ejecutar el script
if __name__=='__main__':
    registrar_umbral()