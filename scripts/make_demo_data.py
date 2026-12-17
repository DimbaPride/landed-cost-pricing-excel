"""Generate the fictitious demo catalogue (25 SKUs, one container). Seeded, so it is reproducible."""
import csv
import json
import random
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
rng = random.Random(1217)

items = [
    ("LED desk lamp", "CNY", 0.9), ("Silicone baking mat", "CNY", 0.25), ("Bamboo cutting board", "CNY", 1.1),
    ("Stainless water bottle 750ml", "CNY", 0.4), ("Yoga mat 6mm", "CNY", 1.3), ("Resistance band set", "CNY", 0.35),
    ("Ceramic pour-over dripper", "EUR", 0.5), ("Linen napkin set (4)", "EUR", 0.3), ("Olive wood spoon set", "EUR", 0.45),
    ("Wireless charger pad", "CNY", 0.2), ("Phone tripod", "CNY", 0.6), ("Cable organiser kit", "CNY", 0.15),
    ("Pet grooming glove", "CNY", 0.1), ("Collapsible dog bowl", "CNY", 0.12), ("Cat window perch", "CNY", 1.4),
    ("Kids drawing tablet", "CNY", 0.3), ("Glass meal-prep set", "CNY", 2.1), ("Spice jar set (12)", "CNY", 1.6),
    ("Leather card holder", "EUR", 0.08), ("Wool beanie", "EUR", 0.12), ("Travel toiletry bag", "USD", 0.3),
    ("Insulated lunch bag", "USD", 0.35), ("Garden kneeler pad", "USD", 0.5), ("Solar path light (4)", "CNY", 1.2),
    ("Shower caddy", "CNY", 0.9),
]
channels = ["Amazon", "Shopify", "Wholesale"]
rows = []
for i, (name, cur, w) in enumerate(items, 1):
    base_usd = rng.uniform(1.5, 14)
    price = {"CNY": base_usd * 7.1, "EUR": base_usd / 1.08, "USD": base_usd}[cur]
    rows.append({
        "sku": f"SKU-{i:03d}",
        "name": name,
        "currency": cur,
        "unit_price": round(price, 2),
        "qty": rng.choice([100, 150, 200, 250, 300, 400, 500, 600, 800, 1000]),
        "unit_weight_kg": w,
        "duty_rate": rng.choice([0.0, 0.025, 0.04, 0.065, 0.08, 0.12]),
        "channel": channels[i % 3],
        "target_margin": rng.choice([0.25, 0.30, 0.35, 0.40]),
        "market_price": round(base_usd * rng.uniform(2.6, 4.2), 2) if i % 5 else "",
    })

with open(DATA / "products.csv", "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0]))
    wr.writeheader()
    wr.writerows(rows)

settings = {
    "_note": "FICTITIOUS demo data. Rates, fees and duties are examples, not real tariffs.",
    "base_currency": "USD",
    "fx_to_base": {"USD": 1, "CNY": 0.1408, "EUR": 1.0815},
    "shipment": {"freight": 4850.0, "broker_fee": 395.0, "insurance_pct": 0.005,
                 "customs_fee_pct": 0.003464, "fx_shock_pct": 0.0},
    "channels": [
        {"name": "Amazon", "fee_pct": 0.15, "fixed_fee": 3.45},
        {"name": "Shopify", "fee_pct": 0.029, "fixed_fee": 0.30},
        {"name": "Wholesale", "fee_pct": 0.0, "fixed_fee": 0.0},
    ],
    "min_margin": 0.20,
}
(DATA / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
print(f"{len(rows)} products written")
