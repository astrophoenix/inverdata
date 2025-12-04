import sys, os
import django

ruta = os.path.realpath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.append(ruta)
# Configurar el entorno de Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "inverdata.settings")
django.setup()

from django.db import transaction
from apps.core.models import MetodoAnalisisIndicador, PesoIndicadorAnual

def insertar_pesos_indicadores_camels(anio_objetivo: int):
    """
    Inserta los pesos de cada indicador CAMELS para un año específico, basados en un enfoque estándar para el mercado ecuatoriano.
    """
    # Pesos por indicador dentro de cada componente
    pesos_por_indicador = {
        'C': {
            'C1': 0.4,  # Patrimonio + Resultados / Activos Inmovilizados
            'C2': 0.3,  # Índice de Capitalización Neto
            'C3': 0.2,  # FK / FI
            'C4': 0.1   # Cartera Improductiva / Patrimonio
        },
        'A': {
            'A1': 0.25,  # Cartera Improductiva Descubierta / Patrimonio + Resultados
            'A2': 0.25,  # Activos Improductivos / Total Activos
            'A3': 0.25,  # Activos Productivos / Total Activos
            'A4': 0.25   # Morosidad de la Cartera Total
        },
        'M': {
            'M1': 0.5,   # Cobertura de la Cartera Problemática
            'M2': 0.3,   # Gastos de Operación / Margen Financiero
            'M3': 0.1,   # Gastos de Operación Estimados / Total Activo Promedio
            'M4': 0.1    # Gastos de Personal Estimados / Activo Promedio
        },
        'E': {
            'E1': 0.4,   # Resultados del Ejercicio / Patrimonio Promedio
            'E2': 0.4,   # Resultados del Ejercicio / Activo Promedio
            'E3': 0.1,   # Fondos Disponibles / Depósitos a Corto Plazo
            'E4': 0.1    # Cartera Bruta / Depósitos a la Vista + a Plazo
        },
        'L': {
            'L1': 1.0    # Margen de Intermediación / Patrimonio o Activo Promedio
        }
    }

    # Insertar pesos para cada indicador
    for componente, indicadores in pesos_por_indicador.items():
        for codigo, peso in indicadores.items():
            # Paso 1: Buscar el indicador por código
            indicador_obj = MetodoAnalisisIndicador.objects.filter(metodo__nombre="CAMELS", codigo=codigo).first()
            
            if indicador_obj:
                indicador = indicador_obj.indicador  # Obtener el indicador relacionado
                
                # Paso 2: Guardar el peso en la base de datos
                with transaction.atomic():
                    obj, created = PesoIndicadorAnual.objects.update_or_create(
                        indicador=indicador,
                        anio=anio_objetivo,
                        defaults={'peso': peso}
                    )
                    if created:
                        print(f"✅ Peso estándar insertado: {indicador.nombre} - {round(peso, 5)}")
                    else:
                        print(f"⚠️ Peso actualizado para {indicador.nombre}: {round(peso, 5)}")
            else:
                print(f"⚠️ No se encontró el indicador con código {codigo}")

    print(f"🎯 Pesos CAMELS insertados exitosamente para el año {anio_objetivo}.")

if __name__=='__main__':
    print("-- Registrar Pesos de Indicadores CAMEL (Metodo Simple)-- ")
    print('Crea o actualiza los pesos de cada indicador que conforma un componente CAMELS.')
    anio_objetivo = int(input("Ingrese el año objetivo: "))
    insertar_pesos_indicadores_camels(anio_objetivo)