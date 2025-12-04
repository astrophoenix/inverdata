from datetime import datetime
from typing import Optional
from dataclasses import dataclass
from typing import List
from decimal import Decimal


@dataclass
class Cobertura:
    tipo_entidad: str
    segmento: int
    monto_cobertura: Decimal

@dataclass
class Indicadores:
    suficiencia_patrimonial: Optional[dict] = None
    rentabilidad: Optional[dict] = None
    liquidez: Optional[dict] = None
    morosidad: Optional[dict] = None
    cobertura_morosidad: Optional[dict] = None

class EntidadFinanciera:
    SEGMENTO1 = 1
    SEGMENTO2 = 2
    SEGMENTO3 = 3
    SEGMENTO4 = 4
    SEGMENTO5 = 5

    ESTADO_ACTIVO = 'A'
    ESTADO_INACTIVO = 'I'

    def __init__(
        self,
        id: int,
        nombre: str,
        cobertura: Cobertura,
        segmento: str = SEGMENTO1,
        estado: str = ESTADO_ACTIVO,
        logo_url: Optional[str] = None,
        creado_en: Optional[datetime] = None,
        actualizado_en: Optional[datetime] = None,
        indicadores: Optional[Indicadores] = None,
        riesgo: Optional[str] = None,
    ):
        self.id = id
        self.nombre = nombre
        self.cobertura = cobertura
        self.segmento = segmento
        self.estado = estado
        self.logo_url = logo_url
        self.creado_en = creado_en
        self.actualizado_en = actualizado_en
        self.indicadores = indicadores
        self.riesgo = riesgo


    def es_activa(self) -> bool:
        return self.estado == self.ESTADO_ACTIVO

    def __repr__(self):
        return f"<EntidadFinanciera {self.nombre} (ID {self.id})>"
    
    @classmethod
    def from_django(cls, model_obj, indicadores=None, riesgo=None):
        entidad = cls(
            id=model_obj.id,
            nombre=model_obj.nombre,
            cobertura=model_obj.cobertura,
            segmento=model_obj.segmento,
            logo_url=model_obj.logo,
            estado=model_obj.get_estado_display(),
            creado_en=model_obj.creado_en,
            actualizado_en=model_obj.actualizado_en
        )

        if riesgo:
            entidad.riesgo = riesgo

        if indicadores:
            if indicadores:
                entidad.indicadores = Indicadores(
                    suficiencia_patrimonial=indicadores.get('SUFICIENCIA PATRIMONIAL', {
                        "valor": 0.0, "variacion": 0.0, "tendencia": 0, "direccion": 0
                    }),
                    rentabilidad=indicadores.get('ROE', {
                        "valor": 0.0, "variacion": 0.0, "tendencia": 0, "direccion": 0
                    }),
                    liquidez=indicadores.get('LIQUIDEZ', {
                        "valor": 0.0, "variacion": 0.0, "tendencia": 0, "direccion": 0
                    }),
                    morosidad=indicadores.get('MOROSIDAD DE LA CARTERA TOTAL', {
                        "valor": 0.0, "variacion": 0.0, "tendencia": 0, "direccion": 0
                    }),
                    cobertura_morosidad=indicadores.get('COBERTURA DE LA CARTERA PROBLEMÁTICA', {
                        "valor": 0.0, "variacion": 0.0, "tendencia": 0, "direccion": 0
                    }),
                )
        
        return entidad


    def to_django(self, model_obj):
        model_obj.nombre = self.nombre
        model_obj.cobertura = self.cobertura
        model_obj.segmento = self.segmento
        model_obj.estado = self.estado
        model_obj.save()
        return model_obj


class IndicadorFinanciero:
    def __init__(self, id, categoria_id, codigo, nombre, definicion,
                 definicion_cuentas_relacionadas, interpretacion, formula,
                 estado, para_analisis, metodo_analisis_ids,
                 creado_en=None, actualizado_en=None):
        self.id = id
        self.categoria_id = categoria_id
        self.codigo = codigo
        self.nombre = nombre
        self.definicion = definicion
        self.definicion_cuentas_relacionadas = definicion_cuentas_relacionadas
        self.interpretacion = interpretacion
        self.formula = formula
        self.estado = estado
        self.para_analisis = para_analisis
        self.metodo_analisis_ids = metodo_analisis_ids
        self.creado_en = creado_en
        self.actualizado_en = actualizado_en

    def __repr__(self):
        return f"<IndicadorFinanciero {self.nombre} (ID {self.id})>"

    @classmethod
    def from_django(cls, model_obj):
        return cls(
            id=model_obj.id,
            categoria_id=model_obj.categoria_id,
            codigo=model_obj.codigo,
            nombre=model_obj.nombre,
            definicion=model_obj.definicion,
            definicion_cuentas_relacionadas=model_obj.definicion_cuentas_relacionadas,
            interpretacion=model_obj.interpretacion,
            formula=model_obj.formula,
            estado=model_obj.estado,
            para_analisis=model_obj.para_analisis,
            metodo_analisis_ids=list(model_obj.metodo_analisis.values_list('id', flat=True)),
            creado_en=model_obj.creado_en,
            actualizado_en=model_obj.actualizado_en,
        )

    def to_django(self, model_obj):
        model_obj.categoria_id = self.categoria_id
        model_obj.codigo = self.codigo
        model_obj.nombre = self.nombre
        model_obj.definicion = self.definicion
        model_obj.definicion_cuentas_relacionadas = self.definicion_cuentas_relacionadas
        model_obj.interpretacion = self.interpretacion
        model_obj.formula = self.formula
        model_obj.estado = self.estado
        model_obj.para_analisis = self.para_analisis
        # método de análisis normalmente requiere set() porque es M2M
        model_obj.save()
        model_obj.metodo_analisis.set(self.metodo_analisis_ids)
        return model_obj


class UmbralIndicador:
    CALIFICACION_EXCELENTE = 1
    CALIFICACION_BUENA = 2
    CALIFICACION_REGULAR = 3
    CALIFICACION_DEBIL = 4
    CALIFICACION_DEFICIENTE = 5

    def __init__(
        self,
        id,
        indicador,
        metodo_analisis,
        limite_inferior,
        limite_superior,
        calificacion,
        descripcion,
        creado_en=None,
        actualizado_en=None
    ):
        self.id = id
        self.indicador = indicador  # Puede ser ID o entidad IndicadorFinanciero
        self.metodo_analisis = metodo_analisis  # Puede ser ID o entidad MetodoAnalisis
        self.limite_inferior = limite_inferior
        self.limite_superior = limite_superior
        self.calificacion = calificacion
        self.descripcion = descripcion
        self.creado_en = creado_en
        self.actualizado_en = actualizado_en

    @classmethod
    def from_django(cls, model_obj):
        return cls(
            id=model_obj.id,
            indicador=model_obj.indicador_id,
            metodo_analisis=model_obj.metodo_analisis_id,
            limite_inferior=model_obj.limite_inferior,
            limite_superior=model_obj.limite_superior,
            calificacion=model_obj.calificacion,
            descripcion=model_obj.descripcion,
            creado_en=model_obj.creado_en,
            actualizado_en=model_obj.actualizado_en,
        )

    def to_django(self, model_obj):
        model_obj.indicador_id = self.indicador if isinstance(self.indicador, int) else self.indicador.id
        model_obj.metodo_analisis_id = (
            self.metodo_analisis if isinstance(self.metodo_analisis, int) else self.metodo_analisis.id
        )
        model_obj.limite_inferior = self.limite_inferior
        model_obj.limite_superior = self.limite_superior
        model_obj.calificacion = self.calificacion
        model_obj.descripcion = self.descripcion
        model_obj.save()
        return model_obj

    def get_calificacion_display(self):
        return {
            1: "Excelente",
            2: "Buena",
            3: "Regular",
            4: "Débil",
            5: "Deficiente",
        }.get(self.calificacion, "Desconocida")


class ValorPeriodoIndicadorEntidad:
    def __init__(self, id, entidad, indicador, valor, mes, anio, creado_en=None, actualizado_en=None):
        self.id = id
        self.entidad = entidad  # Puede ser instancia de EntidadFinanciera o su ID
        self.indicador = indicador  # Puede ser instancia de IndicadorFinanciero o su ID
        self.valor = valor
        self.mes = mes
        self.anio = anio
        self.creado_en = creado_en
        self.actualizado_en = actualizado_en

    @classmethod
    def from_django(cls, model_obj):
        return cls(
            id=model_obj.id,
            entidad=model_obj.entidad_id,  # o EntidadFinanciera.from_django(model_obj.entidad)
            indicador=model_obj.indicador_id,  # o IndicadorFinanciero.from_django(model_obj.indicador)
            valor=model_obj.valor,
            mes=model_obj.mes,
            anio=model_obj.anio,
            creado_en=model_obj.creado_en,
            actualizado_en=model_obj.actualizado_en
        )

    def to_django(self, model_obj):
        model_obj.entidad_id = self.entidad if isinstance(self.entidad, int) else self.entidad.id
        model_obj.indicador_id = self.indicador if isinstance(self.indicador, int) else self.indicador.id
        model_obj.valor = self.valor
        model_obj.mes = self.mes
        model_obj.anio = self.anio
        model_obj.save()
        return model_obj


@dataclass
class IndicadorPeriodoEntidad:
    nombre: str
    valor: float
    interpretacion: Optional[str]
    calificacion: Optional[int]

@dataclass
class IndicadorCAMELS:
    nombre: str
    calificacion: int
    calificacion_exacta: float
    salud_financiera: float
    interpretacion: str
    indicadores: List[IndicadorPeriodoEntidad]

@dataclass
class CategoriaIndicadores:
    categoria: str
    indicadores: List[IndicadorPeriodoEntidad]

@dataclass            
class CalificacionRiesgo:
    calificacion: int
    estado: str
    riesgo_crediticio: str


@dataclass
class IndicadorFinancieroPeriodoValor:
    nombre: str
    valor: float
    

@dataclass
class ComponenteCAMEL:
    nombre: str
    nombre_corto: str
    calificacion: int
    valor_estandarizado: Decimal
    estado: str
    interpretacion: str
    indicadores: List[IndicadorFinancieroPeriodoValor]
    

@dataclass
class ResumenEntidad:
    entidad: EntidadFinanciera
    indicadores_camels: List[IndicadorCAMELS]
    indicadores_generales: List[CategoriaIndicadores]
    calificacion_riesgo: CalificacionRiesgo
    conclusion: str

@dataclass
class ResumenMetricasEntidad:
    entidad: EntidadFinanciera
    puntaje_general: float
    calificacion: int
    estado: str
    riesgo: str
    componentes_camel: List[ComponenteCAMEL]
    componentes_seps: List[CategoriaIndicadores]
    