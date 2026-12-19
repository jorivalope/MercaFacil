"""
Cálculo del precio de venta de un producto.

Conceptos que usa una tienda:
  - Costo: lo que le cuesta el producto al tendero (lo que paga al proveedor).
  - Markup: porcentaje que se SUMA sobre el costo.       precio = costo × (1 + markup)
  - Margen: porcentaje de ganancia DENTRO del precio.      precio = costo ÷ (1 − margen)
    Ejemplo con costo $1.000 y 30 %:
        markup 30 % -> precio $1.300 (la ganancia es el 23 % del precio)
        margen 30 % -> precio $1.429 (la ganancia es el 30 % del precio)
  - Descuento: se resta del precio antes del IVA (en Colombia el descuento
    comercial reduce la base sobre la que se cobra el IVA).
  - IVA: 19 % sobre la base después del descuento.
"""
import math
from dataclasses import dataclass, field

from mercafacil.config import IVA
from mercafacil.logica.validacion import ErrorValidacion

MODO_MARGEN = "margen"
MODO_MARKUP = "markup"


@dataclass
class ResultadoPrecio:
    costo: float
    modo: str
    porcentaje: float
    precio_sin_iva: float          # costo + ganancia, antes del descuento
    descuento_pct: float
    descuento_valor: float
    base_gravable: float           # precio sin IVA después del descuento
    iva_pct: float
    iva_valor: float
    precio_final: float            # lo que paga el cliente
    ganancia: float                # precio_final sin IVA - costo (incluye el redondeo)
    margen_real: float             # ganancia / (precio_final sin IVA)
    markup_real: float             # ganancia / costo
    ajuste_redondeo: float = 0.0
    advertencias: list[str] = field(default_factory=list)

    @property
    def vende_a_perdida(self) -> bool:
        return self.ganancia < 0

    def pasos(self) -> list[tuple[str, float]]:
        """Desglose paso a paso, para mostrarle al usuario de dónde sale el precio."""
        nombre = "Margen" if self.modo == MODO_MARGEN else "Markup"
        filas = [
            ("Costo del producto", self.costo),
            (f"+ Ganancia ({nombre} {self.porcentaje * 100:g} %)", self.precio_sin_iva - self.costo),
            ("= Precio antes de IVA", self.precio_sin_iva),
        ]
        if self.descuento_valor:
            filas += [
                (f"− Descuento ({self.descuento_pct * 100:g} %)", -self.descuento_valor),
                ("= Base gravable", self.base_gravable),
            ]
        filas.append((f"+ IVA ({self.iva_pct * 100:g} %)", self.iva_valor))
        if self.ajuste_redondeo:
            filas.append(("± Ajuste por redondeo", self.ajuste_redondeo))
        filas.append(("= PRECIO FINAL AL CLIENTE", self.precio_final))
        return filas


def precio_antes_de_iva(costo: float, porcentaje: float, modo: str) -> float:
    """Aplica el margen o el markup al costo."""
    if modo == MODO_MARKUP:
        return costo * (1 + porcentaje)
    if modo == MODO_MARGEN:
        if porcentaje >= 1:
            # Con margen 100 % la fórmula divide por cero: el precio sería infinito.
            raise ErrorValidacion(
                "El margen debe ser menor que 100 %. Un margen del 100 % significaría "
                "que el producto no costó nada. Si quieres duplicar el costo, usa markup 100 %."
            )
        return costo / (1 - porcentaje)
    raise ErrorValidacion(f"Modo de cálculo desconocido: {modo}")


def calcular_precio_venta(
    costo: float,
    porcentaje: float,
    modo: str = MODO_MARGEN,
    descuento: float = 0.0,
    iva: float = IVA,
    redondeo: int = 0,
) -> ResultadoPrecio:
    """
    Calcula el precio final al cliente.

    costo:      costo unitario en pesos (> 0)
    porcentaje: margen o markup como fracción (0.30 = 30 %)
    descuento:  fracción entre 0 y 1
    iva:        fracción (0.19)
    redondeo:   0 para no redondear, o 50 / 100 / 1000 para redondear hacia arriba
                el precio final (en las tiendas no se manejan precios como $3.217).
    """
    if costo <= 0:
        raise ErrorValidacion("El costo debe ser mayor que cero.")
    if porcentaje < 0:
        raise ErrorValidacion("El porcentaje de ganancia no puede ser negativo.")
    if not 0 <= descuento < 1:
        raise ErrorValidacion("El descuento debe estar entre 0 % y 99 %.")

    precio_sin_iva = precio_antes_de_iva(costo, porcentaje, modo)
    descuento_valor = precio_sin_iva * descuento
    base = precio_sin_iva - descuento_valor
    iva_valor = base * iva
    final = base + iva_valor

    ajuste = 0.0
    if redondeo and redondeo > 0:
        redondeado = math.ceil(round(final, 6) / redondeo) * redondeo
        ajuste = redondeado - final
        ajuste = 0.0 if abs(ajuste) < 1e-9 else ajuste
        final = redondeado
    # El desglose (base, IVA, ajuste) suma exactamente el precio final. La ganancia real
    # se calcula sobre lo que de verdad recibe la tienda: el precio final sin su IVA.
    base_real = final / (1 + iva)
    ganancia = base_real - costo
    resultado = ResultadoPrecio(
        costo=costo, modo=modo, porcentaje=porcentaje,
        precio_sin_iva=precio_sin_iva,
        descuento_pct=descuento, descuento_valor=descuento_valor,
        base_gravable=base, iva_pct=iva, iva_valor=iva_valor,
        precio_final=final, ganancia=ganancia,
        margen_real=ganancia / base_real if base_real else 0.0,
        markup_real=ganancia / costo,
        ajuste_redondeo=ajuste,
    )

    if resultado.vende_a_perdida:
        resultado.advertencias.append(
            "¡Cuidado! Con ese descuento vendes por debajo del costo y pierdes "
            "dinero en cada unidad."
        )
    elif resultado.margen_real < 0.05:
        resultado.advertencias.append(
            "El margen real es menor al 5 %: la ganancia es muy baja para cubrir "
            "arriendo, servicios y empleados."
        )
    if porcentaje > 3:
        resultado.advertencias.append(
            "El porcentaje de ganancia es mayor al 300 %. Revisa que no sea un error de digitación."
        )
    return resultado


@dataclass
class AnalisisPrecio:
    costo: float
    precio_final: float
    base: float
    iva_valor: float
    ganancia: float
    margen: float
    markup: float


def analizar_precio_existente(costo: float, precio_final: float, iva: float = IVA) -> AnalisisPrecio:
    """
    Cálculo inverso: el tendero ya tiene un precio en la góndola y quiere saber
    cuánto está ganando realmente.
    """
    if costo <= 0:
        raise ErrorValidacion("El costo debe ser mayor que cero.")
    if precio_final <= 0:
        raise ErrorValidacion("El precio de venta debe ser mayor que cero.")
    base = precio_final / (1 + iva)
    ganancia = base - costo
    return AnalisisPrecio(
        costo=costo, precio_final=precio_final, base=base,
        iva_valor=precio_final - base, ganancia=ganancia,
        margen=ganancia / base, markup=ganancia / costo,
    )


def desglosar_iva(valor_con_iva: float, iva: float = IVA) -> tuple[float, float]:
    """Separa un valor que ya incluye IVA en (base, iva)."""
    base = valor_con_iva / (1 + iva)
    return base, valor_con_iva - base
