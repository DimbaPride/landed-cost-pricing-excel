"""Landed cost and selling price engine.

Pure functions, no I/O. The Excel workbook built by ``landed.workbook`` uses the
same formulas as live cell formulas; ``scripts/reconcile.ps1`` proves both give
the same numbers.

Definitions (all money in the base currency, USD by default):

* FOB unit (base)   = supplier unit price * FX rate to base * (1 + FX shock)
* Freight           = shipment freight, allocated to each line by weight
* Insurance         = insurance % * line FOB
* Duty              = duty rate * line FOB (customs value = FOB)
* Customs fee       = customs fee % * line FOB
* Broker fee        = shipment broker fee, allocated to each line by FOB value
* Landed unit cost  = (line FOB + freight + insurance + duty + customs fee + broker) / qty
* Target price      = (landed unit + channel fixed fee) / (1 - channel fee % - target margin)
* List price        = smallest X.99 that is >= target price
* Net margin        = (price - price * fee % - fixed fee - landed unit) / price
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


class PricingError(ValueError):
    pass


@dataclass(frozen=True)
class Shipment:
    freight: float
    broker_fee: float
    insurance_pct: float
    customs_fee_pct: float
    fx_shock_pct: float = 0.0


@dataclass(frozen=True)
class Channel:
    name: str
    fee_pct: float
    fixed_fee: float


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    currency: str
    unit_price: float
    qty: int
    unit_weight_kg: float
    duty_rate: float
    channel: str
    target_margin: float
    market_price: float | None = None


@dataclass
class Line:
    sku: str
    fob_unit: float
    line_fob: float
    freight: float
    insurance: float
    duty: float
    customs_fee: float
    broker: float
    landed_line: float
    landed_unit: float
    target_price: float
    list_price: float
    net_margin: float
    unit_profit: float
    flags: list[str] = field(default_factory=list)


def round_to_99(price: float) -> float:
    """Smallest value ending in .99 that is >= price.

    The inner round() removes float noise so 12.99 stays 12.99 (12.99 + 0.01
    is 13.000000000000002 in binary floating point)."""
    if price <= 0:
        raise PricingError("price must be positive")
    return math.ceil(round(price + 0.01, 6)) - 0.01


def target_price(landed_unit: float, fee_pct: float, fixed_fee: float, margin: float) -> float:
    denom = 1 - fee_pct - margin
    if denom <= 0:
        raise PricingError(
            f"fee {fee_pct:.2%} + margin {margin:.2%} >= 100%: no price reaches this margin"
        )
    return (landed_unit + fixed_fee) / denom


def net_margin(price: float, landed_unit: float, fee_pct: float, fixed_fee: float) -> float:
    return (price - price * fee_pct - fixed_fee - landed_unit) / price


def allocate(total: float, weights: list[float]) -> list[float]:
    s = sum(weights)
    if s <= 0:
        raise PricingError("allocation base sums to zero")
    return [total * w / s for w in weights]


def compute(
    products: list[Product],
    shipment: Shipment,
    fx: dict[str, float],
    channels: dict[str, Channel],
    min_margin: float = 0.0,
) -> list[Line]:
    if not products:
        raise PricingError("no products")
    for p in products:
        if p.qty <= 0:
            raise PricingError(f"{p.sku}: qty must be > 0")
        if p.currency not in fx:
            raise PricingError(f"{p.sku}: no FX rate for {p.currency}")
        if p.channel not in channels:
            raise PricingError(f"{p.sku}: unknown channel {p.channel}")

    def rate(cur: str) -> float:
        # the shock moves foreign currencies only; the base currency has rate 1
        return fx[cur] if fx[cur] == 1 else fx[cur] * (1 + shipment.fx_shock_pct)

    fob_unit = [p.unit_price * rate(p.currency) for p in products]
    line_fob = [u * p.qty for u, p in zip(fob_unit, products)]
    freight = allocate(shipment.freight, [p.unit_weight_kg * p.qty for p in products])
    broker = allocate(shipment.broker_fee, line_fob)

    out: list[Line] = []
    for i, p in enumerate(products):
        ch = channels[p.channel]
        ins = shipment.insurance_pct * line_fob[i]
        duty = p.duty_rate * line_fob[i]
        cfee = shipment.customs_fee_pct * line_fob[i]
        landed_line = line_fob[i] + freight[i] + ins + duty + cfee + broker[i]
        landed_unit = landed_line / p.qty
        tp = target_price(landed_unit, ch.fee_pct, ch.fixed_fee, p.target_margin)
        lp = round_to_99(tp)
        nm = net_margin(lp, landed_unit, ch.fee_pct, ch.fixed_fee)
        flags = []
        if nm < min_margin:
            flags.append("LOW MARGIN")
        if p.market_price is not None and lp > p.market_price:
            flags.append("ABOVE MARKET")
        out.append(
            Line(
                sku=p.sku,
                fob_unit=fob_unit[i],
                line_fob=line_fob[i],
                freight=freight[i],
                insurance=ins,
                duty=duty,
                customs_fee=cfee,
                broker=broker[i],
                landed_line=landed_line,
                landed_unit=landed_unit,
                target_price=tp,
                list_price=lp,
                net_margin=nm,
                unit_profit=lp * nm,
                flags=flags,
            )
        )
    return out
