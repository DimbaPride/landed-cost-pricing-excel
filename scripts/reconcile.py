"""Compare real-Excel values (eval/excel_values.json, from excel_read.ps1)
with the Python engine, at base FX and with a +10% FX shock.
Writes eval/reconciliation.md and exits 1 on any mismatch over 1 cent."""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from landed.engine import compute  # noqa: E402
from landed.io import load  # noqa: E402

TOL = 0.005  # half a cent

products, ship, fx, ch, minm, _ = load(ROOT / "data")
xl = json.loads((ROOT / "eval" / "excel_values.json").read_text(encoding="utf-8-sig"))

report = ["# Reconciliation: Python engine vs real Microsoft Excel",
          "",
          f"Workbook recalculated by Excel {xl['excel_version']} through COM "
          "(`scripts/excel_read.ps1`), then compared field by field with `landed.engine`. "
          f"Tolerance: {TOL} USD on money, 0.00005 on margins. FICTITIOUS demo data.",
          ""]
bad = 0
for label, key, shock in (("Base FX", "base", 0.0), ("FX shock +10% (set in Excel)", "fx_shock_10pct", 0.10)):
    lines = compute(products, replace(ship, fx_shock_pct=shock), fx, ch, minm)
    xrows = {r["sku"]: r for r in xl[key]}
    n_checks = worst = 0
    mism = []
    for l in lines:
        x = xrows[l.sku]
        for f in ("landed_unit", "target_price", "list_price", "net_margin"):
            d = abs(getattr(l, f) - x[f])
            worst = max(worst, d)
            n_checks += 1
            if d > (0.00005 if f == "net_margin" else TOL):
                mism.append(f"{l.sku} {f}: python {getattr(l, f):.6f} excel {x[f]:.6f}")
        n_checks += 1
        if " ".join(l.flags) != (x["flags"] or ""):
            mism.append(f"{l.sku} flags: python '{' '.join(l.flags)}' excel '{x['flags']}'")
    bad += len(mism)
    flagged = sum(1 for l in lines if l.flags)
    report += [f"## {label}", "",
               f"- SKUs: {len(lines)}; checks: {n_checks}; mismatches: {len(mism)}",
               f"- Largest numeric difference: {worst:.2e}",
               f"- SKUs flagged: {flagged}",
               ""]
    report += [f"  - {m}" for m in mism]
    if key == "base":
        report += ["| SKU | Landed unit | List price | Net margin | Flags |", "|---|---:|---:|---:|---|"]
        report += [f"| {l.sku} | {l.landed_unit:.2f} | {l.list_price:.2f} | {l.net_margin:.1%} | {' '.join(l.flags)} |"
                   for l in lines]
        report.append("")

s = xl["summary"]
report += ["## Excel summary sheet (base FX)", ""]
report += [f"- {k}: {v:,.2f}" if isinstance(v, float) else f"- {k}: {v}" for k, v in s.items()]
report += ["", f"**Result: {'PASS' if bad == 0 else 'FAIL'}** ({bad} mismatches)."]
(ROOT / "eval" / "reconciliation.md").write_text("\n".join(report) + "\n", encoding="utf-8")
print("\n".join(report[-1:]))
sys.exit(1 if bad else 0)
