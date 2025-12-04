from decimal import Decimal
#from dateutil.relativedelta import relativedelta
from datetime import date
from typing import Optional
from apps.core.models import EntidadFinanciera as EntidadFinancieraModel
from apps.core.models import UmbralIndicador as UmbralIndicadorModel 
from apps.core.models import MetodoAnalisis as MetodoAnalisisModel
from apps.core.models import ValorPeriodoIndicadorEntidad as ValorPeriodoIndicadorEntidadModel
from apps.core.models import MetodoAnalisisIndicador as MetodoAnalisisIndicadorModel
from apps.core.models import PesoIndicadorAnual as PesoIndicadorAnualModel
from apps.core.models import SituacionIndicadorPeriodo as SituacionIndicadorPeriodoModel
from apps.core.models import IndicadorFinanciero as IndicadorFinancieroModel
from apps.core.models import EstadisticaHistoricaIndicador as EstadisticaHistoricaIndicadorModel
# from apps.core.models import MetodoAnalisisIndicador as MetodoAnalisisIndicadorModels
from apps.core.models import EvaluacionRiesgoEntidad as EvaluacionRiesgoEntidadModel
from collections import defaultdict


class Repository:

    def obtener_entidades(self):
        return EntidadFinancieraModel.objects.all()

    def riesgo_por_entidad(self, entidad_id):
        # Última calificacion de riesgo contraparte
        riesgo_contraparte = ' - '
        riesgo = EvaluacionRiesgoEntidadModel.objects.select_related('entidad').filter(entidad__id=entidad_id).order_by('-anio', '-mes').first()
        if riesgo:
            if riesgo.puntaje_total > 0:
                riesgo_contraparte = riesgo.evaluacion_total;
                
        return riesgo_contraparte
    
    def obtener_indicadores_resumen_entidad(self, entidades, mes, anio):
        indicadores_relevantes = [
            'SUFICIENCIA PATRIMONIAL',
            'LIQUIDEZ',
            'ROE',
            'MOROSIDAD DE LA CARTERA TOTAL',
            'COBERTURA DE LA CARTERA PROBLEMÁTICA'
        ]
        entidades_ids = [e.id for e in entidades]

        #valores = ValorPeriodoIndicadorEntidadModel.objects.select_related('indicador', 'entidad').filter(
        #    entidad__id__in=entidades_ids,
        #    mes=mes,
        #    anio=anio,
        #    indicador__nombre__in=indicadores_relevantes
        #)

        valores = ValorPeriodoIndicadorEntidadModel.objects.select_related('indicador', 'entidad').filter(
            entidad__id__in=entidades_ids,
            mes=mes,
            anio=anio,
            indicador__nombre__in=indicadores_relevantes
        ).only(
            'valor', 'variacion', 'tendencia', 'direccion_tendencia', 'indicador__nombre', 'entidad__id'
        )

        # Agrupar por entidad
        agrupado = defaultdict(dict)
        for valor in valores:
            agrupado[valor.entidad.id][valor.indicador.nombre] = {
                "valor": float(valor.valor),
                "variacion": float(valor.variacion),
                "tendencia": valor.tendencia,
                "direccion": valor.direccion_tendencia,
            }

        return agrupado
    
    # def obtener_indicadores_resumen_entidad_old2(self, entidad, mes, anio):
    #     indicadores_relevantes = [
    #         'SUFICIENCIA PATRIMONIAL',
    #         'LIQUIDEZ',
    #         'ROE',
    #         'MOROSIDAD DE LA CARTERA TOTAL',
    #         'COBERTURA DE LA CARTERA PROBLEMÁTICA'
    #     ]

    #     valores = ValorPeriodoIndicadorEntidadModel.objects.select_related('indicador').filter(
    #         entidad=entidad,
    #         mes=mes,
    #         anio=anio,
    #         indicador__nombre__in=indicadores_relevantes
    #     )

    #     resultado = {}
    #     for valor in valores:
    #         resultado[valor.indicador.nombre] = {
    #             "valor": float(valor.valor),
    #             "variacion": float(valor.variacion),
    #             "tendencia": valor.tendencia,
    #             "direccion": valor.direccion_tendencia,
    #         }

    #     return resultado


    # def obtener_indicadores_resumen_entidad_old(self, entidad, mes, anio):
    #     # Diccionario de nombres clave que usarás en el frontend y sus equivalentes exactos en la BD
    #     indicadores_relevantes = ['SUFICIENCIA PATRIMONIAL', 
    #                               'LIQUIDEZ', 
    #                               'ROE', 
    #                               'MOROSIDAD DE LA CARTERA TOTAL', 
    #                               'COBERTURA DE LA CARTERA PROBLEMÁTICA']


    #     valores = ValorPeriodoIndicadorEntidadModel.objects.select_related('indicador').filter(
    #         entidad=entidad,
    #         mes=mes,
    #         anio=anio,
    #         indicador__nombre__in=indicadores_relevantes
    #     )

        
    #     resultado = {
    #         nombre: float(next((v.valor for v in valores if v.indicador.nombre == nombre), Decimal(0.00))) 
    #         for nombre in indicadores_relevantes
    #     }

    #     return resultado

    def obtener_metodo_camels(self):
        return MetodoAnalisisModel.objects.get(nombre__iexact="CAMELS")

    def obtener_indicadores_categoria(self, metodo, categoria):
        return MetodoAnalisisIndicadorModel.objects.filter(
            metodo=metodo,
            categoria=categoria
        ).select_related('indicador')

    def obtener_valor_indicador(self, indicador, entidad_id, mes, anio):
        return ValorPeriodoIndicadorEntidadModel.objects.get(
            indicador=indicador,
            entidad__id=entidad_id,
            mes=mes,
            anio=anio
        )

    def obtener_valores_indice_por_entidad_periodo(self, entidad_id: int, mes: int, anio: int):
        return ValorPeriodoIndicadorEntidadModel.objects.select_related("indicador", "indicador__categoria").filter(
            entidad_id=entidad_id,
            mes=mes,
            anio=anio
        )
    
    def obtener_situacion_indicador(self, indicador: IndicadorFinancieroModel, mes: int, anio: int) -> Optional[SituacionIndicadorPeriodoModel]:
        """
        Busca el SC y SA para el indicador en un mes y año determinado.
        """
        return SituacionIndicadorPeriodoModel.objects.filter(
            indicador=indicador,
            mes=mes,
            anio=anio
        ).first()

    def obtener_peso_indicador(self, indicador: IndicadorFinancieroModel, anio: int) -> Optional[PesoIndicadorAnualModel]:
        """
        Busca el peso asignado al indicador en el año dado.
        """
        return PesoIndicadorAnualModel.objects.filter(
            indicador=indicador,
            anio=anio
        ).first()
    

    def obtener_situacion_indicador_periodo(self, indicador, anio: int, mes: int, segmento: str) -> Optional[SituacionIndicadorPeriodoModel]:
        """
        Recupera la Situación Crítica (SC) y Situación Adecuada (SA) de un indicador dado el año, mes y segmento.
        """
        try:
            return SituacionIndicadorPeriodoModel.objects.get(
                indicador=indicador,
                anio=anio,
                mes=mes,
                segmento=segmento
            )
        except SituacionIndicadorPeriodoModel.DoesNotExist:
            return None
        
    def obtener_ponderacion_indicador(self, indicador, anio: int) -> Optional[PesoIndicadorAnualModel]:
        """
        Recupera el valor ponderado de un indicador que es parte de un componente CAMEL.
        """
        try:
            return PesoIndicadorAnualModel.objects.get(
                indicador=indicador,
                anio=anio,
            )
        except PesoIndicadorAnualModel.DoesNotExist:
            return None


    def obtener_historicos_indicador(self, indicador, mes: int, anio: int, segmento:int) -> Optional[EstadisticaHistoricaIndicadorModel]:
        
        # Mapear mes a trimestre
        if 1 <= mes <= 3:
            trimestre_ref = 'Q1'
        elif 4 <= mes <= 6:
            trimestre_ref = 'Q2'
        elif 7 <= mes <= 9:
            trimestre_ref = 'Q3'
        elif 10 <= mes <= 12:
            trimestre_ref = 'Q4'
        else:
            raise ValueError("Mes inválido. Debe estar entre 1 y 12.")

        # Lógica existente para obtener trimestre anterior
        TRIMESTRES_ORDENADOS = ['Q1', 'Q2', 'Q3', 'Q4']
        idx_actual = TRIMESTRES_ORDENADOS.index(trimestre_ref)
        if idx_actual == 0:
            trimestre_anterior = 'Q4'
            anio_anterior = anio - 1
        else:
            trimestre_anterior = TRIMESTRES_ORDENADOS[idx_actual - 1]
            anio_anterior = anio

        try:
            return EstadisticaHistoricaIndicadorModel.objects.get(
                indicador=indicador,
                anio_hasta=anio_anterior,
                trimestre_hasta=trimestre_anterior,
                segmento=segmento,
            )
        except EstadisticaHistoricaIndicadorModel.DoesNotExist:
            return None

