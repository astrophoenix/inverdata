from decimal import Decimal
from decimal import Decimal, ROUND_HALF_UP


def escalar(valor: Decimal, sc: Decimal, sa: Decimal, mejor_si_sube: bool) -> Decimal:
    if mejor_si_sube:
        return max(Decimal("0"), min((valor - sc) / (sa - sc), Decimal("1")))
    else:
        return max(Decimal("0"), min((sc - valor) / (sc - sa), Decimal("1")))


def calcular_z_score(valor: float, media: float, desviacion: float, mejor_si_sube: bool) -> Decimal:
    """
    Calcula el Z-score estandarizado para un valor de indicador.

    :param valor: El valor porcentual mensual del indicador.
    :param media: Media histórica del indicador.
    :param desviacion: Desviación estándar histórica del indicador.
    :param mejor_si_sube: True si valores más altos son mejores, False si valores más bajos son mejores.
    :return: Z-score como Decimal con 4 decimales.
    """
    if desviacion == 0:
        return Decimal('0.0000')  # Evitar división por cero

    z = (float(valor) - media) / desviacion

    # Invertir si valores más bajos son mejores
    if not mejor_si_sube:
        z *= -1  

    return Decimal(z).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
