import sys, os
import django

ruta = os.path.realpath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.append(ruta)
# Configurar el entorno de Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "inverdata.settings")
django.setup()

import pandas as pd
from decimal import Decimal
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from django.db import transaction
from collections import defaultdict

from apps.core.models import ValorPeriodoIndicadorEntidad, IndicadorFinanciero
from apps.core.models import MetodoAnalisisIndicador, PesoIndicadorAnual


def calcular_y_guardar_pesos_por_anio(anio_objetivo: int):
    """
    Calcula y guarda los pesos de cada indicador CAMELS basado en Análisis de Componentes Principales (PCA) por componente.
    """
    print(f"⚙️Calculando pesos CAMELS para el año {anio_objetivo}...")

    anio_inicio = anio_objetivo - 3  # Considerar últimos 4 años

    # Paso 1: Obtener IDs de indicadores que pertenecen a CAMELS, agrupados por componente
    componentes_camels = {
        'C': ['C1', 'C2', 'C3', 'C4'],  # Reemplazar con los códigos reales de los indicadores
        'A': ['A1', 'A2', 'A3', 'A4'],
        'M': ['M1', 'M2', 'M3', 'M4'],
        'E': ['E1', 'E2', 'E3', 'E4'],
        'L': ['L1'],
    }

    # Paso 2: Filtrar todos los valores históricos de esos indicadores
    indicadores_camels_ids = MetodoAnalisisIndicador.objects.filter(metodo__nombre="CAMELS").values_list('indicador_id', flat=True)
    
    # Obtener los valores de los indicadores
    valores = ValorPeriodoIndicadorEntidad.objects.filter(
        indicador_id__in=indicadores_camels_ids,
        anio__gte=anio_inicio,
        anio__lte=anio_objetivo
    ).select_related('indicador')

    if not valores.exists():
        print("⚠️ No se encontraron datos históricos suficientes para calcular pesos.")
        return

    # Paso 3: Crear matriz de datos (cada fila = un periodo, columnas = indicadores)
    data = defaultdict(dict)
    for v in valores:
        key = f"{v.anio}-{v.mes:02d}"
        indicador_obj = MetodoAnalisisIndicador.objects.filter(metodo__nombre="CAMELS", indicador=v.indicador).first()
        data[key][indicador_obj.codigo] = float(v.valor)

    df = pd.DataFrame.from_dict(data, orient='index').sort_index()

    # Verificar qué columnas existen en el DataFrame
    print(f"📝 Columnas disponibles en el DataFrame: {df.columns.tolist()}")

    # Eliminar columnas (indicadores) que tengan datos faltantes
    df = df.dropna(axis=1)

    if df.shape[1] == 0:
        print("⚠️ Después de limpiar nulos, no hay suficientes indicadores para calcular pesos.")
        return

    # Normalizar los datos una sola vez
    scaler = StandardScaler()
    datos_normalizados = scaler.fit_transform(df)

    # Paso 4: Calcular pesos por componente usando PCA
    for componente, indicadores in componentes_camels.items():
        # Obtener los 'id' de los indicadores del componente actual
        indicadores_presentes = []
        for indicador_codigo in indicadores:
            # Obtener el id del indicador a partir del código (C1 -> id1)
            print("indicador_codigo: " + str(indicador_codigo))
            indicador_obj = MetodoAnalisisIndicador.objects.filter(metodo__nombre="CAMELS", codigo=indicador_codigo).first().indicador
            if indicador_obj:
                indicadores_presentes.append(indicador_obj.id)

        # Verificar si todos los indicadores están presentes en el DataFrame
        print(indicadores)
        print('----------')
        print(df.columns)
        indicadores_no_encontrados = set(indicadores) - set(df.columns)
        if indicadores_no_encontrados:
            print(f"⚠️ Algunos indicadores para el componente {componente} no están presentes en los datos: {indicadores_no_encontrados}")
            continue  # Saltar este componente si faltan indicadores
        
        # Filtrar solo los indicadores presentes
        df_componente = df[indicadores]

        # Aplicar PCA
        pca = PCA()
        pca.fit(datos_normalizados[:, df.columns.get_indexer(indicadores_presentes)])

        # Obtener la importancia de cada indicador dentro del componente
        importancia_variables = pca.components_[0]  # Primer componente principal
        pesos = {col: abs(val) for col, val in zip(df_componente.columns, importancia_variables)}

        # Normalizar pesos para que sumen 1 en el componente
        suma_pesos = sum(pesos.values())
        pesos_normalizados = {k: v / suma_pesos for k, v in pesos.items()}

        # Paso 5: Guardar los pesos en la base de datos
        for codigo, peso in pesos_normalizados.items():
            #indicador = IndicadorFinanciero.objects.get(id=indicador_id)
            indicador = MetodoAnalisisIndicador.objects.filter(metodo__nombre="CAMELS", codigo=indicador_codigo).first().indicador
            obj, created = PesoIndicadorAnual.objects.update_or_create(
                indicador=indicador,
                anio=anio_objetivo,
                defaults={'peso': peso}
            )
            print(f"✅ Peso actualizado para {componente}: {indicador.nombre} ({indicador.codigo}) - {round(peso, 5)}")

    print(f"🎯 Pesos CAMELS recalculados exitosamente para el año {anio_objetivo}.")


# Ejecutar el script
if __name__=='__main__':
    print("-- Registrar Pesos de Indicadores CAMEL -- ")
    print('Crea o actualiza los registros pesos de cada indicador que conforma un componente CAMELS.')
    anio_objetivo = int(input("Ingrese el año objetivo: "))
    calcular_y_guardar_pesos_por_anio(anio_objetivo)