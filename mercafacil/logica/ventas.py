"""
Cálculo de los totales de una venta o una cotización.

En la tienda los precios de la góndola ya incluyen el IVA. Por eso:
    subtotal  = suma de (cantidad × precio)               (con IVA)
    descuento = subtotal × % de descuento
    total     = subtotal − descuento                       (lo que paga el cliente)
    base      = total ÷ 1,19                               (valor sin IVA)
    iva       = total − base
"""
from dataclasses import dataclass

from mercafacil.config import IVA
from mercafacil.logica.validacion import ErrorValidacion


@dataclass
class Item:
    nombre: str
    cantidad: float
    precio: float              # precio unitario con IVA
    costo: float = 0.0         # costo unitario (0 si no se conoce, ej. ítem libre en cotización)
    producto_id: int | None = None

    @property
    def subtotal(self) -> float:
        return self.cantidad * self.precio


@dataclass
class Totales:
    subtotal: float
    descuento_pct: float
    descuento: float
    total: float
    base: float
    iva: float
    costo: float
    utilidad: float
    unidades: float


def calcular_totales(items: list[Item], descuento_pct: float = 0.0, iva: float = IVA) -> Totales:
    if not 0 <= descuento_pct < 1:
        raise ErrorValidacion("El descuento debe estar entre 0 % y 99 %.")
    subtotal = sum(i.subtotal for i in items)
    descuento = subtotal * descuento_pct
    total = subtotal - descuento
    base = total / (1 + iva)
    costo = sum(i.cantidad * i.costo for i in items)
    return Totales(
        subtotal=subtotal, descuento_pct=descuento_pct, descuento=descuento,
        total=total, base=base, iva=total - base, costo=costo,
        utilidad=base - costo, unidades=sum(i.cantidad for i in items),
    )


def calcular_cambio(total: float, recibido: float) -> float:
    """Devuelve el cambio para el cliente o lanza un error si el dinero no alcanza."""
    if recibido < total:
        from mercafacil.logica.formato import pesos
        raise ErrorValidacion(
            f"El dinero recibido ({pesos(recibido)}) no alcanza para pagar {pesos(total)}. "
            f"Faltan {pesos(total - recibido)}."
        )
    return recibido - total
