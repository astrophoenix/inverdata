from django.db import models
from decimal import Decimal

ACTIVO = 'A'
INACTIVO = 'I'
EN_LIQUIDACION = 'L'
EXTINTA = 'X'

ESTADO_CHOICES = [
    (ACTIVO, 'Activo'),
    (EN_LIQUIDACION, 'En Liquidación'),
    (EXTINTA, 'Extinta'),
    (INACTIVO, 'Inactivo'),    
]

SEGMENTO1 = 1
SEGMENTO2 = 2
SEGMENTO3 = 3
SEGMENTO4 = 4
SEGMENTO5 = 5

SEGMENTO_CHOICES = [
    (1, 'Segmento 1'),
    (2, 'Segmento 2'),
    (3, 'Segmento 3'),
]
SEGMENTO1 = 1


class CoberturaCosede(models.Model):
    TIPO_ENTIDAD_CHOICES = [
        ('banco', 'Banco'),
        ('cooperativa', 'Cooperativa'),
        ('mutualista', 'Mutualista'),
    ]

    tipo_entidad = models.CharField(max_length=20, choices=TIPO_ENTIDAD_CHOICES)
    segmento = models.PositiveSmallIntegerField(null=True, blank=True)
    monto_cobertura = models.DecimalField(max_digits=10, decimal_places=2)

    creado_en = models.DateTimeField(auto_now=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('tipo_entidad', 'segmento')
        verbose_name = "Cobertura COSEDE"
        verbose_name_plural = "Coberturas COSEDE"

    def __str__(self):
        if self.segmento:
            return f"{self.get_tipo_entidad_display()} - Segmento {self.segmento}: ${self.monto_cobertura}"
        return f"{self.get_tipo_entidad_display()}: ${self.monto_cobertura}"


class EntidadFinanciera(models.Model):
    
    cobertura = models.ForeignKey(CoberturaCosede, on_delete=models.CASCADE) # Categoría General
    ruc = models.CharField(max_length=13, null=True, blank=True)
    nombre = models.CharField(max_length=255, unique=True)
    segmento = models.PositiveSmallIntegerField(choices=SEGMENTO_CHOICES, default=SEGMENTO1, null=True, blank=True)
    estado = models.CharField(max_length=2, choices=ESTADO_CHOICES, default=ACTIVO)
    logo = models.ImageField(upload_to='logos_entidades/', null=True, blank=True)
    tiene_calificacion_riesgo = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def get_estado_display(self):
        estado_dict = dict(ESTADO_CHOICES)
        return estado_dict.get(self.estado, self.estado)


    def __str__(self):
        return self.nombre
    


class CategoriaIndicador(models.Model):

    nombre = models.CharField(max_length=255, unique=True)
    estado = models.CharField(max_length=8, choices=ESTADO_CHOICES, default=ACTIVO)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nombre


class MetodoAnalisis(models.Model):
    nombre = models.CharField(max_length=100)  # Ej: CAMELS, PEARLS, Altman Z, etc.
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nombre


class CategoriaMetodoAnalisis(models.Model):
    nombre = models.CharField(max_length=100)
    nombre_corto = models.CharField(max_length=25, null=True, blank=True)
    metodo = models.ForeignKey(MetodoAnalisis, on_delete=models.CASCADE, related_name='categorias')
    peso = models.DecimalField(max_digits=10, decimal_places=5, default=0)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.nombre


class IndicadorFinanciero(models.Model):
    categoria = models.ForeignKey(CategoriaIndicador, on_delete=models.CASCADE) # Categoría General
    codigo = models.IntegerField()
    nombre = models.CharField(max_length=255, unique=True)
    nombre_corto = models.CharField(max_length=25, null=True, blank=True)
    # mejor_si_sube = models.BooleanField(default=False)
    definicion = models.TextField(null=True, blank=True)
    definicion_cuentas_relacionadas = models.TextField()
    interpretacion = models.TextField(null=True, blank=True)
    formula = models.CharField(max_length=255, unique=True)
    estado = models.CharField(max_length=8, choices=ESTADO_CHOICES, default=ACTIVO)
    para_analisis = models.BooleanField(default=False)
    metodo_analisis = models.ManyToManyField(MetodoAnalisis, blank=True)  # CAMELS, PEARLS, etc.
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    #@property
    #def hasphid(self):
    #    return hashids.encode(self.id)

    def __str__(self):
        return self.nombre


class MetodoAnalisisIndicador(models.Model):
    metodo = models.ForeignKey(MetodoAnalisis, on_delete=models.CASCADE)
    indicador = models.ForeignKey(IndicadorFinanciero, on_delete=models.CASCADE)
    categoria = models.ForeignKey(CategoriaMetodoAnalisis, on_delete=models.CASCADE, null=True, blank=True)
    ponderacion = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # Ej. 50.00 (%)
    codigo = models.CharField(max_length=10, null=True, blank=True)
    mejor_si_sube = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)


class ValorPeriodoIndicadorEntidad(models.Model):
    entidad = models.ForeignKey(EntidadFinanciera, on_delete=models.CASCADE)
    indicador = models.ForeignKey(IndicadorFinanciero, on_delete=models.CASCADE)
    valor = models.DecimalField(max_digits=15, decimal_places=5)
    mes = models.IntegerField()
    anio = models.IntegerField()
    variacion = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tendencia = models.SmallIntegerField(default=0) 
    direccion_tendencia = models.SmallIntegerField(default=0)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('entidad', 'indicador', 'mes', 'anio')
        indexes = [
            models.Index(fields=['entidad', 'mes', 'anio']),
            models.Index(fields=['indicador']),
            models.Index(fields=['mes', 'anio']),
        ]

    def __str__(self):
        return f"{self.entidad.nombre} - {self.indicador.nombre} ({self.mes}/{self.anio})"


class PuntoCorteIndicador(models.Model):
    indicador = models.ForeignKey(IndicadorFinanciero, on_delete=models.CASCADE)
    segmento = models.PositiveSmallIntegerField(default=0)

    # Estadísticas base del indicador en ese segmento
    media = models.DecimalField(max_digits=10, decimal_places=5, default=0)
    desviacion = models.DecimalField(max_digits=10, decimal_places=5, default=0)
    nivel_confianza = models.DecimalField(max_digits=6, decimal_places=4, default=0)
    valor_z = models.DecimalField(max_digits=10, decimal_places=5, default=0)

    # Rango del corte (un intervalo de decisión)
    valor_min = models.DecimalField(max_digits=15, decimal_places=5, null=True, blank=True)
    valor_max = models.DecimalField(max_digits=15, decimal_places=5, null=True, blank=True)

    puntaje = models.PositiveSmallIntegerField(default=0)

    # Desde qué periodo se calculó la muestra (48 meses hacia atrás)
    anio_base = models.PositiveIntegerField()
    mes_base = models.PositiveIntegerField()

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["indicador", "segmento"]),
        ]
        
        constraints = [
            models.UniqueConstraint(
                fields=['indicador', 'segmento', 'anio_base', 'mes_base', 'nivel_confianza', 'valor_z'],
                name="unique_punto_corte_periodo_confianzav3"
            )
        ]

        ordering = ["indicador_id", "segmento", "anio_base", "mes_base", "valor_min"]


    def __str__(self):
        return f"Id: {self.pk}, {self.indicador.nombre}, Segmento: {self.segmento}, Rangos: ({self.valor_min} - {self.valor_max}), Puntaje: {self.puntaje}"


class EvaluacionIndicadorEntidad(models.Model):
    entidad = models.ForeignKey(EntidadFinanciera, on_delete=models.CASCADE)
    indicador = models.ForeignKey(IndicadorFinanciero, on_delete=models.CASCADE)

    # Fecha del análisis
    anio = models.PositiveIntegerField()
    mes = models.PositiveIntegerField()

    # Resultado de evaluación
    media_movil = models.DecimalField(max_digits=15, decimal_places=5)
    puntaje = models.IntegerField()
    puntaje_ponderado = models.DecimalField(max_digits=10, decimal_places=5)

    # Parámetros usados en el cálculo
    ponderacion_indicador = models.DecimalField(max_digits=6, decimal_places=4)
    peso_categoria = models.DecimalField(max_digits=6, decimal_places=4)

    # Punto de corte usado (permite rastrear los umbrales aplicados en ese mes)
    punto_corte = models.ForeignKey(PuntoCorteIndicador, on_delete=models.PROTECT)

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("entidad", "indicador", "anio", "mes")
        indexes = [
            models.Index(fields=["entidad", "indicador", "anio", "mes"]),
        ]

    def __str__(self):
        return f"{self.entidad.nombre} - {self.indicador.nombre} ({self.mes}/{self.anio})"


class ValorPeriodoIndicador(models.Model):
    
    indicador = models.ForeignKey(IndicadorFinanciero, on_delete=models.CASCADE)
    valor = models.DecimalField(max_digits=15, decimal_places=5) # Valor VT_TOTAL SEGMENTO N
    mes = models.IntegerField()
    anio = models.IntegerField()
    segmento = models.PositiveSmallIntegerField(default=0)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("indicador", "anio", "mes", "segmento")
        indexes = [
            models.Index(fields=["indicador", "anio", "mes", "segmento"]),
        ]
        ordering = ["indicador_id", "anio", "mes", "segmento"]


class PesoMetodoRiesgo(models.Model):
    # Representa el peso de cada método de evaluación 
    tiene_calificacion_riesgo = models.BooleanField()  # True: con calificadora, False: sin
    metodo = models.ForeignKey(MetodoAnalisis, on_delete=models.CASCADE)
    peso = models.DecimalField(max_digits=5, decimal_places=2)  # Ej: 80%

    class Meta:
        unique_together = ('tiene_calificacion_riesgo', 'metodo')


class EvaluacionMetodoRiesgo(models.Model):
    # Representa el puntaje y evaluación de cada método que obtuvo una entidad (puntaje y evaluación)
    entidad = models.ForeignKey(EntidadFinanciera, on_delete=models.CASCADE)
    anio = models.IntegerField()
    mes = models.IntegerField()
    metodo = models.ForeignKey(MetodoAnalisis, on_delete=models.CASCADE)
    puntaje = models.DecimalField(max_digits=5, decimal_places=2)
    evaluacion = models.CharField(max_length=3)  # Código A1, A2, ..., E

    class Meta:
        unique_together = ('entidad', 'anio', 'mes', 'metodo')


class EvaluacionRiesgoEntidad(models.Model):
    # Representa el puntaje y evaluación final de una entidad de cada mes
    entidad = models.ForeignKey(EntidadFinanciera, on_delete=models.CASCADE)
    anio = models.IntegerField()
    mes = models.IntegerField()
    puntaje_total = models.DecimalField(max_digits=10, decimal_places=2)
    evaluacion_total = models.CharField(max_length=3)

    class Meta:
        unique_together = ('entidad', 'anio', 'mes')
    
class ValorPeriodoTrimestralIndicadorEntidad(models.Model):
    
    Q1 = 'Q1'
    Q2 = 'Q2'
    Q3 = 'Q3'
    Q4 = 'Q4'
    
    TRIMESTRES_CHOICES = {
        (Q1, '1'),
        (Q2, '2'),
        (Q3, '3'),
        (Q4, '4'),
    }
    entidad = models.ForeignKey(EntidadFinanciera, on_delete=models.CASCADE)
    indicador = models.ForeignKey(IndicadorFinanciero, on_delete=models.CASCADE)
    valor = models.DecimalField(max_digits=15, decimal_places=2)
    trimestre = models.CharField(max_length=2, choices=TRIMESTRES_CHOICES, default=Q1)
    anio = models.IntegerField()
    
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('entidad', 'indicador', 'trimestre', 'anio')

    def __str__(self):
        return f"{self.entidad.nombre} - {self.indicador.nombre} ({self.trimestres}/{self.anio})"


class EstadisticaHistoricaIndicador(models.Model):
    Q1 = 'Q1'
    Q2 = 'Q2'
    Q3 = 'Q3'
    Q4 = 'Q4'
    
    TRIMESTRES_CHOICES = {
        (Q1, 'Q1'),
        (Q2, 'Q2'),
        (Q3, 'Q3'),
        (Q4, 'Q4'),
    }

    indicador = models.ForeignKey(IndicadorFinanciero, on_delete=models.CASCADE)
    trimestre_desde = models.CharField(max_length=2, choices=ValorPeriodoTrimestralIndicadorEntidad.TRIMESTRES_CHOICES)
    anio_desde = models.IntegerField()
    trimestre_hasta = models.CharField(max_length=2, choices=ValorPeriodoTrimestralIndicadorEntidad.TRIMESTRES_CHOICES)
    anio_hasta = models.IntegerField()
    media = models.DecimalField(max_digits=15, decimal_places=4)
    desviacion = models.DecimalField(max_digits=15, decimal_places=4)
    segmento = models.CharField(max_length=10)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)



class SituacionIndicadorPeriodo(models.Model):
    segmento = models.CharField(max_length=10)
    indicador = models.ForeignKey(IndicadorFinanciero, on_delete=models.CASCADE)
    anio = models.IntegerField()
    media_historica = models.DecimalField(max_digits=10, decimal_places=5, null=True, blank=True)
    desviacion_historica = models.DecimalField(max_digits=10, decimal_places=5, null=True, blank=True)
    situacion_critica = models.DecimalField(max_digits=10, decimal_places=5, null=True, blank=True)
    situacion_adecuada = models.DecimalField(max_digits=10, decimal_places=5, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = (('indicador', 'anio', 'segmento'),)

    def __str__(self):
        return f"{self.indicador.nombre} ({self.anio})"
    

class PesoIndicadorAnual(models.Model):
    indicador = models.ForeignKey(IndicadorFinanciero, on_delete=models.CASCADE)
    anio = models.IntegerField()
    peso = models.DecimalField(max_digits=10, decimal_places=5)

    class Meta:
        unique_together = ('indicador', 'anio')

    
class UmbralIndicador(models.Model):

    EXCELENTE = 1
    BUENA = 2
    REGULAR = 3
    DEBIL = 4
    DEFICIENTE = 5

    CALIFICACION_CAMEL_CHOICES = [
        (EXCELENTE, 'Excelente'),
        (BUENA, 'Buena'),
        (REGULAR, 'Regular'),
        (DEBIL, 'Débil'),
        (DEFICIENTE, 'Deficiente'),
    ]


    indicador = models.ForeignKey(IndicadorFinanciero, on_delete=models.CASCADE, related_name="umbrales")
    metodo_analisis = models.ForeignKey(MetodoAnalisis, on_delete=models.CASCADE, null=True, blank=True)

    limite_inferior = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    limite_superior = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    calificacion = models.PositiveSmallIntegerField(choices=CALIFICACION_CAMEL_CHOICES)
    descripcion = models.TextField()
    creado_en = models.DateTimeField(auto_now=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    @classmethod
    def get_calificacion_display(cls, value):
        return dict(cls.CALIFICACION_CAMEL_CHOICES).get(value)

    def __str__(self):
        if self.limite_superior:
            return f"{self.indicador.nombre}: {self.limite_inferior}% - {self.limite_superior}%"
        return f"{self.indicador.nombre}: Mayor a {self.limite_inferior}%"
    



class FirmaCalificadora(models.Model):
    # Empresa que realiza la calificación de riesgo
    nombre = models.CharField(max_length=255, unique=True)
    creado_en = models.DateTimeField(auto_now=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nombre


class CalificacionRiesgo(models.Model):
    # Calificación de Riesgo con su descripción que otorgan las firmas calificadoras
    codigo = models.CharField(max_length=10, unique=True)  # Ej: 'AA-', 'BBB+'
    descripcion = models.TextField(blank=True, null=True)
    creado_en = models.DateTimeField(auto_now=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.codigo
    
class CalificacionEntidad(models.Model):
    # Calificación que recibe una entidad de forma periódica (fecha de corte)
    entidad = models.ForeignKey(EntidadFinanciera, on_delete=models.CASCADE)
    firma = models.ForeignKey(FirmaCalificadora, on_delete=models.CASCADE)
    fecha_corte = models.DateField() # última fecha de calificación de riesgo vigente
    calificacion_riesgo = models.ForeignKey(CalificacionRiesgo, on_delete=models.SET_NULL, null=True)
    creado_en = models.DateTimeField(auto_now=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.entidad.nombre} - {self.firma.nombre} ({self.fecha_corte}) - {self.calificacion_riesgo.codigo}"
    
    class Meta:
        unique_together = ('entidad', 'firma', 'fecha_corte')
