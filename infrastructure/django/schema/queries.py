# infrastructure/django/schema/queries.py

import graphene
from infrastructure.utils.hashid import decode_id
from .types import EntidadFinancieraType, ResumenEntidadType, ResumenMetricasEntidadType
from domain.usecases.usecases import listar_entidades
from domain.usecases.usecases import obtener_metricas_entidad


class Query(graphene.ObjectType):
    
    # Entidad Financiera 
    entidadesFinancieras = graphene.List(
        EntidadFinancieraType, 
        mes=graphene.Int(required=True),
        anio=graphene.Int(required=True),
    )
    
    resumenMetricasEntidad = graphene.Field(
        ResumenMetricasEntidadType,
        entidad_id=graphene.String(required=True),
        mes=graphene.Int(required=True),
        anio=graphene.Int(required=True)
    )
    
    
    # Como ejecutar en el navegador:
    # query {
    #    entidadesFinancieras {
    #        hashid
    #        nombre
    #        segmento
    #        estado
    #    }
    # }

    def resolve_entidadesFinancieras(self, info, mes, anio, **kwargs):
        return listar_entidades(mes, anio)

    
    # query {
        # resumenEntidad(entidadId: 1, mes: 3, anio: 2024) {
            # entidad {
                # nombre
                # segmento
                # estado
            # }
            # indicadoresCamels {
                # categoria
                # calificacion
            # }
            # indicadoresGenerales {
                # nombre
                # valor
                # calificacion
            # }
            # calificacionRiesgo {
                # promedio
                # estado
                # riesgoCrediticio
                # calificacion
            # }
        # }
    # }
        
    def resolve_resumenMetricasEntidad(self, info, entidad_id, mes, anio):
        entidad_id = decode_id(entidad_id)
        return obtener_metricas_entidad(entidad_id, mes, anio)
    