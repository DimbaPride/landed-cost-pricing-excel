"""Load the demo inputs (data/settings.json + data/products.csv)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from .engine import Channel, Product, Shipment


def load(data_dir: Path):
    s = json.loads((data_dir / "settings.json").read_text(encoding="utf-8"))
    shipment = Shipment(**s["shipment"])
    fx = {k: float(v) for k, v in s["fx_to_base"].items()}
    channels = {c["name"]: Channel(**c) for c in s["channels"]}
    products = []
    with open(data_dir / "products.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            products.append(
                Product(
                    sku=r["sku"],
                    name=r["name"],
                    currency=r["currency"],
                    unit_price=float(r["unit_price"]),
                    qty=int(r["qty"]),
                    unit_weight_kg=float(r["unit_weight_kg"]),
                    duty_rate=float(r["duty_rate"]),
                    channel=r["channel"],
                    target_margin=float(r["target_margin"]),
                    market_price=float(r["market_price"]) if r["market_price"] else None,
                )
            )
    return products, shipment, fx, channels, float(s["min_margin"]), s
