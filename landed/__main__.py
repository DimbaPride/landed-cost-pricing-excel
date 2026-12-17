"""python -m landed  ->  out/pricing.csv, out/pricing.json, out/landed-cost-pricing.xlsx"""
import csv
import json
from dataclasses import asdict
from pathlib import Path

from .engine import compute
from .io import load
from .workbook import build

ROOT = Path(__file__).resolve().parent.parent


def main():
    products, ship, fx, ch, minm, settings = load(ROOT / "data")
    lines = compute(products, ship, fx, ch, minm)
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    rows = []
    for l in lines:
        d = asdict(l)
        d["flags"] = " ".join(l.flags)
        rows.append(d)
    with open(out / "pricing.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out / "pricing.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    build(products, settings, out / "landed-cost-pricing.xlsx")
    flagged = sum(1 for l in lines if l.flags)
    print(f"{len(lines)} SKUs priced, {flagged} flagged -> {out}")


if __name__ == "__main__":
    main()
