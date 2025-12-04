import graphene
from graphene_django.types import DjangoObjectType
from infrastructure.utils.hashid import encode_id
from apps.core.models import (
    EntidadFinanciera, 
    IndicadorFinanciero, 
    ValorPeriodoIndicadorEntidad, 
    UmbralIndicador)


class CoberturaType(graphene.ObjectType):
    id = graphene.String()
    tipoentidad = graphene.String()
    segmento = graphene.Int()
    monto_cobertura = graphene.Float()
    estado = graphene.String()


class IndicadorConVariacionType(graphene.ObjectType):
    valor = graphene.Float()
    variacion = graphene.Float()
    tendencia = graphene.Int()
    direccion = graphene.Int()


class IndicadoresType(graphene.ObjectType):
    suficiencia_patrimonial = graphene.Field(IndicadorConVariacionType)
    rentabilidad = graphene.Field(IndicadorConVariacionType)
    liquidez = graphene.Field(IndicadorConVariacionType)
    morosidad = graphene.Field(IndicadorConVariacionType)
    cobertura_morosidad = graphene.Field(IndicadorConVariacionType)
    # eficiencia = graphene.Float()


class EntidadFinancieraType(graphene.ObjectType):
    id = graphene.String()
    nombre = graphene.String()
    segmento = graphene.String()
    cobertura = graphene.Field(CoberturaType)
    estado = graphene.String()
    indicadores = graphene.Field(IndicadoresType)
    riesgo = graphene.String()
    logo_url = graphene.String()
    


    def resolve_id(self, info):
       return encode_id(self.id)


class IndicadorFinancieroValorType(graphene.ObjectType):
    nombre = graphene.String()
    valor = graphene.Float()
    interpretacion = graphene.String()
    calificacion = graphene.Int()


class IndicadorCAMELSType(graphene.ObjectType):
    nombre = graphene.String()
    calificacion = graphene.Int()
    calificacion_exacta = graphene.Float()
    salud_financiera = graphene.Float()
    interpretacion = graphene.String()
    indicadores = graphene.List(IndicadorFinancieroValorType)


class CategoriaIndicadoresType(graphene.ObjectType):
    categoria = graphene.String()
    indicadores = graphene.List(IndicadorFinancieroValorType)


class CalificacionRiesgoType(graphene.ObjectType):
    calificacion = graphene.Int()
    estado = graphene.String()
    riesgo_crediticio = graphene.String()


class IndicadorFinancieroPeriodoValorType(graphene.ObjectType):
    nombre = graphene.String()
    valor = graphene.Float()


class ComponenteCAMELType(graphene.ObjectType):
    nombre = graphene.String()
    nombre_corto = graphene.String()
    calificacion = graphene.Int()
    valor_estandarizado = graphene.Float()
    estado = graphene.String()
    interpretacion = graphene.String()
    indicadores = graphene.List(IndicadorFinancieroPeriodoValorType)
    

class ResumenEntidadType(graphene.ObjectType):
    entidad = graphene.Field(EntidadFinancieraType)
    indicadores_camels = graphene.List(IndicadorCAMELSType)
    indicadores_generales = graphene.List(CategoriaIndicadoresType)
    calificacion_riesgo = graphene.Field(CalificacionRiesgoType)
    conclusion = graphene.String()


class ResumenMetricasEntidadType(graphene.ObjectType):
    entidad = graphene.Field(EntidadFinancieraType)
    puntaje_general = graphene.Float()
    calificacion = graphene.Int()
    estado = graphene.String()
    riesgo = graphene.String()
    componentes_camel = graphene.List(ComponenteCAMELType)
    componentes_seps = graphene.List(CategoriaIndicadoresType)