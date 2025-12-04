# analisis/servicios/analisis_financiero.py

from decimal import Decimal
from ..models import MetodoAnalisis, ValorPeriodoIndicadorEntidad, UmbralIndicador


class AnalisisFinanciero:
    def __init__(self, entidad, mes, anio):
        self.entidad = entidad
        self.mes = mes
        self.anio = anio

    def obtener_valor_indicador(self, indicador):
        try:
            valor_obj = ValorPeriodoIndicadorEntidad.objects.get(
                entidad=self.entidad,
                indicador=indicador,
                mes=self.mes,
                anio=self.anio,
            )
            return valor_obj.valor
        except ValorPeriodoIndicadorEntidad.DoesNotExist:
            return None

    def evaluar_con_umbral(self, indicador, valor, metodo_analisis):
        umbrales = UmbralIndicador.objects.filter(indicador=indicador, metodo_analisis=metodo_analisis)

        for umbral in umbrales:
            if (
                (umbral.limite_superior is None and valor >= umbral.limite_inferior) or
                (umbral.limite_superior is not None and umbral.limite_inferior <= valor <= umbral.limite_superior)
            ):
                return umbral.calificacion, umbral.descripcion

        return None, "Valor fuera de rango definido."

    def analisis_camels(self):
        analisis = []
        metodo = MetodoAnalisis.objects.get(nombre__iexact="CAMELS")
        indicadores = metodo.indicadores.all()

        for indicador in indicadores:
            valor = self.obtener_valor_indicador(indicador)
            if valor is None:
                analisis.append({
                    "indicador": indicador.nombre,
                    "valor": None,
                    "calificacion": None,
                    "descripcion": "Sin datos disponibles para este periodo.",
                })
                continue

            calificacion, descripcion = self.evaluar_con_umbral(indicador, valor, metodo)

            analisis.append({
                "indicador": indicador.nombre,
                "valor": float(valor),
                "calificacion": calificacion,
                "descripcion": descripcion,
            })

        return analisis
