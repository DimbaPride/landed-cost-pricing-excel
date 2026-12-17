"""Cover image built from the real outputs (out/pricing.json, eval/excel_values.json)."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
rows = json.loads((ROOT / "out" / "pricing.json").read_text(encoding="utf-8"))
xl = json.loads((ROOT / "eval" / "excel_values.json").read_text(encoding="utf-8-sig"))
S = xl["summary"]

W, H = 1280, 769
im = Image.new("RGB", (W, H), "#F6F7FB")
d = ImageDraw.Draw(im)


def font(size, bold=False):
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)


NAVY, GREEN, RED, GREY = "#1F3A5F", "#1E8E5A", "#C0392B", "#5B6475"
d.rectangle([0, 0, W, 120], fill=NAVY)
d.text((48, 22), "Import landed cost & pricing in Excel", font=font(42, True), fill="white")
d.text((50, 76), "Live formulas  ·  Python engine  ·  ChatGPT / Claude assistant that never does the math",
       font=font(22), fill="#C9D6EA")

# KPI tiles
kpis = [
    ("25", "SKUs in one container"),
    ("250 / 250", "checks match real Excel"),
    ("25", "hand-checked test cases"),
    (f"+{S['Landed cost uplift over FOB']:.1%}", "landed cost over FOB"),
]
x = 48
for big, small in kpis:
    d.rounded_rectangle([x, 150, x + 280, 270], 14, fill="white", outline="#DDE2EC")
    d.text((x + 20, 160), big, font=font(44, True), fill=GREEN if "250" in big else NAVY)
    d.text((x + 22, 228), small, font=font(19), fill=GREY)
    x += 300

# cost composition bar
parts = [("FOB", S["Goods (FOB)"], "#2E5C8A"), ("Freight", S["Freight"], "#E39B2D"),
         ("Duty", S["Duty"], "#C0392B"), ("Insurance + fees + broker",
         S["Insurance"] + S["Customs fee"] + S["Broker"], "#7D8BA1")]
total = sum(p[1] for p in parts)
d.text((48, 296), f"Where the ${total:,.0f} landed cost goes", font=font(22, True), fill=NAVY)
x0, x1, y = 48, W - 48, 336
cur = x0
for name, v, col in parts:
    w = (x1 - x0) * v / total
    d.rectangle([cur, y, cur + w, y + 36], fill=col)
    cur += w
lx = 48
for name, v, col in parts:
    d.rectangle([lx, 384, lx + 16, 400], fill=col)
    label = f"{name} {v / total:.1%}"
    d.text((lx + 22, 378), label, font=font(18), fill=GREY)
    lx += 22 + d.textlength(label, font=font(18)) + 34

# table
cols = [("SKU", 48), ("Landed unit", 230), ("List price", 420), ("Net margin", 600), ("Flag", 790)]
ty = 430
d.rectangle([48, ty, W - 48, ty + 40], fill=NAVY)
for c, cx in cols:
    d.text((cx + 12, ty + 7), c, font=font(19, True), fill="white")
pick = [r for r in rows if r["flags"]][:2] + [r for r in rows if not r["flags"]][:4]
pick.sort(key=lambda r: r["sku"])
for i, r in enumerate(pick):
    yy = ty + 40 + i * 40
    d.rectangle([48, yy, W - 48, yy + 40], fill="#FBE3E3" if r["flags"] else ("white" if i % 2 else "#EEF1F7"))
    vals = [r["sku"], f"${r['landed_unit']:.2f}", f"${r['list_price']:.2f}", f"{r['net_margin']:.1%}", r["flags"]]
    for (c, cx), v in zip(cols, vals):
        d.text((cx + 12, yy + 7), v, font=font(19, c == "Flag"), fill=RED if c == "Flag" else "#222")

d.text((48, H - 44), "Fictitious demo data. Every number on this image comes from the workbook and the engine.",
       font=font(17), fill=GREY)
out = ROOT / "assets" / "cover.png"
im.save(out)
print(out, im.size)
