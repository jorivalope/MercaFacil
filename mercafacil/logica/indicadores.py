"""
Indicadores financieros y de marketing para la tienda.

  - Punto de equilibrio: cuánto hay que vender para no perder ni ganar.
  - ROI (retorno de la inversión): cuánto se gana por cada peso invertido.
  - CAC (costo de adquisición de clientes): cuánto cuesta conseguir un cliente nuevo.
  - Utilidad del mes: lo que realmente queda después de costos y gastos.
"""
import math
from dataclasses import dataclass

from mercafacil.logica.validacion import ErrorValidacion


@dataclass
class PuntoEquilibrio:
    costos_fijos: float
    precio_unitario: float
    costo_variable: float
    margen_contribucion: float      # lo que deja cada unidad para pagar los costos fijos
    razon_contribucion: float       # margen de contribución / precio
    unidades: int                   # unidades a vender (redondeado hacia arriba)
    ventas_pesos: float             # ventas necesarias en pesos
    unidades_diarias: float         # suponiendo 30 días de apertura


def punto_equilibrio(costos_fijos: float, precio_unitario: float, costo_variable: float,
                     dias_mes: int = 30) -> PuntoEquilibrio:
    if costos_fijos <= 0:
        raise ErrorValidacion("Los costos fijos deben ser mayores que cero.")
    if precio_unitario <= 0:
        raise ErrorValidacion("El precio de venta debe ser mayor que cero.")
    margen = precio_unitario - costo_variable
    if margen <= 0:
        # Si cada venta deja pérdida, no existe un punto de equilibrio.
        raise ErrorValidacion(
            "El precio de venta debe ser mayor que el costo variable. Si no, cada "
            "venta deja pérdida y nunca se alcanza el punto de equilibrio."
        )
    unidades = math.ceil(round(costos_fijos / margen, 6))
    return PuntoEquilibrio(
        costos_fijos=costos_fijos, precio_unitario=precio_unitario,
        costo_variable=costo_variable, margen_contribucion=margen,
        razon_contribucion=margen / precio_unitario, unidades=unidades,
        ventas_pesos=unidades * precio_unitario,
        unidades_diarias=unidades / dias_mes,
    )


@dataclass
class ROI:
    inversion: float
    ingresos: float
    ganancia: float
    roi: float                      # fracción: 0.5 = 50 %
    por_cada_peso: float            # pesos que vuelven por cada peso invertido

    @property
    def interpretacion(self) -> str:
        if self.roi > 0:
            return (f"Por cada $1 invertido recuperas el peso y ganas "
                    f"${self.roi:,.2f} adicionales.".replace(",", "X").replace(".", ",").replace("X", "."))
        if self.roi == 0:
            return "Recuperas exactamente lo invertido: no ganas ni pierdes."
        return "La inversión dio pérdida: recuperaste menos de lo que invertiste."


def roi(inversion: float, ingresos: float) -> ROI:
    if inversion <= 0:
        raise ErrorValidacion("La inversión debe ser mayor que cero (no se puede dividir por cero).")
    ganancia = ingresos - inversion
    r = ganancia / inversion
    return ROI(inversion, ingresos, ganancia, r, ingresos / inversion)


@dataclass
class CAC:
    gasto_marketing: float
    clientes_nuevos: int
    cac: float
    ganancia_por_compra: float
    compras_para_recuperar: float | None


def cac(gasto_marketing: float, clientes_nuevos: int, ganancia_por_compra: float = 0) -> CAC:
    if gasto_marketing <= 0:
        raise ErrorValidacion("El gasto en publicidad debe ser mayor que cero.")
    if clientes_nuevos <= 0:
        raise ErrorValidacion(
            "Debe haber al menos 1 cliente nuevo. Con 0 clientes el costo por cliente no se puede calcular."
        )
    valor = gasto_marketing / clientes_nuevos
    compras = None
    if ganancia_por_compra > 0:
        compras = valor / ganancia_por_compra
    return CAC(gasto_marketing, clientes_nuevos, valor, ganancia_por_compra, compras)


@dataclass
class Utilidad:
    ingresos: float          # ventas sin IVA
    costo_ventas: float
    gastos: float
    utilidad_bruta: float
    utilidad_neta: float
    margen_bruto: float
    margen_neto: float


def utilidad(ingresos: float, costo_ventas: float, gastos: float) -> Utilidad:
    if ingresos < 0 or costo_ventas < 0 or gastos < 0:
        raise ErrorValidacion("Los valores no pueden ser negativos.")
    bruta = ingresos - costo_ventas
    neta = bruta - gastos
    return Utilidad(
        ingresos, costo_ventas, gastos, bruta, neta,
        bruta / ingresos if ingresos else 0.0,
        neta / ingresos if ingresos else 0.0,
    )
