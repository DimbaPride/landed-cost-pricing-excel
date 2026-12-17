"""Build the master workbook with LIVE Excel formulas (no pasted values).

Change any yellow input cell (FX, freight, duty, margin, channel fee) and every
landed cost, price and flag recalculates in Excel or Google Sheets.
Only functions that exist in Excel 2010+ and Google Sheets are used
(VLOOKUP, ROUNDUP, ROUND, SUMPRODUCT, COUNTIF): no FILTER/LET/XLOOKUP.
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .engine import Product

INPUT = PatternFill("solid", fgColor="FFF4C2")
HEAD = PatternFill("solid", fgColor="1F3A5F")
RED = PatternFill("solid", fgColor="F8D0D0")
WHITE_B = Font(bold=True, color="FFFFFF")
BOLD = Font(bold=True)
MONEY = '"$"#,##0.00'
PCT = "0.0%"
RATE = "0.0000"

COLS = [
    # header, width, format, formula template (None = input value)
    ("SKU", 10, None, None),
    ("Product", 28, None, None),
    ("Currency", 9, None, None),
    ("Supplier unit price", 12, "#,##0.00", None),
    ("Qty", 7, "#,##0", None),
    ("Unit weight kg", 9, "0.00", None),
    ("Duty rate", 8, PCT, None),
    ("Channel", 11, None, None),
    ("Target margin", 9, PCT, None),
    ("Market price", 10, MONEY, None),
    ("FX to USD", 9, RATE, "=IF(VLOOKUP(C{r},FX,2,FALSE)=1,1,VLOOKUP(C{r},FX,2,FALSE)*(1+FxShock))"),
    ("FOB unit USD", 10, MONEY, "=D{r}*K{r}"),
    ("Line FOB", 11, MONEY, "=L{r}*E{r}"),
    ("Line weight kg", 9, "#,##0.0", "=F{r}*E{r}"),
    ("Freight (by kg)", 11, MONEY, "=Freight*N{r}/SUM(N$2:N${last})"),
    ("Insurance", 10, MONEY, "=InsurancePct*M{r}"),
    ("Duty", 10, MONEY, "=G{r}*M{r}"),
    ("Customs fee", 10, MONEY, "=CustomsFeePct*M{r}"),
    ("Broker (by value)", 11, MONEY, "=BrokerFee*M{r}/SUM(M$2:M${last})"),
    ("Landed line", 12, MONEY, "=M{r}+O{r}+P{r}+Q{r}+R{r}+S{r}"),
    ("Landed unit", 10, MONEY, "=T{r}/E{r}"),
    ("Channel fee %", 9, PCT, "=VLOOKUP(H{r},Channels,2,FALSE)"),
    ("Channel fixed fee", 9, MONEY, "=VLOOKUP(H{r},Channels,3,FALSE)"),
    ("Target price", 10, MONEY, "=(U{r}+W{r})/(1-V{r}-I{r})"),
    ("List price (.99)", 10, MONEY, "=ROUNDUP(ROUND(X{r}+0.01,6),0)-0.01"),
    ("Net margin", 9, PCT, "=(Y{r}-Y{r}*V{r}-W{r}-U{r})/Y{r}"),
    ("Profit / unit", 10, MONEY, "=Y{r}*Z{r}"),
    ("Flags", 24, None,
     '=TRIM(IF(Z{r}<MinMargin,"LOW MARGIN ","")&IF(AND(J{r}<>"",Y{r}>J{r}),"ABOVE MARKET",""))'),
]


def _define(wb, name, ref):
    from openpyxl.workbook.defined_name import DefinedName
    wb.defined_names[name] = DefinedName(name, attr_text=ref)


def build(products: list[Product], settings: dict, path: Path) -> Path:
    wb = Workbook()

    # ---------- Settings
    st = wb.active
    st.title = "Settings"
    st["A1"] = "Settings - FICTITIOUS demo values. Yellow cells are inputs."
    st["A1"].font = Font(bold=True, size=13)
    st["A3"], st["B3"] = "Currency", "Rate to USD"
    for c in ("A3", "B3"):
        st[c].font = WHITE_B
        st[c].fill = HEAD
    fx_rows = list(settings["fx_to_base"].items())
    for i, (cur, rate) in enumerate(fx_rows, start=4):
        st.cell(i, 1, cur)
        c = st.cell(i, 2, rate)
        c.fill, c.number_format = INPUT, RATE
    fx_end = 3 + len(fx_rows)
    _define(wb, "FX", f"Settings!$A$4:$B${fx_end}")

    sh = settings["shipment"]
    params = [
        ("Freight (container, USD)", sh["freight"], MONEY, "Freight"),
        ("Customs broker fee (USD)", sh["broker_fee"], MONEY, "BrokerFee"),
        ("Insurance % of FOB", sh["insurance_pct"], "0.00%", "InsurancePct"),
        ("Customs fee % of FOB", sh["customs_fee_pct"], "0.0000%", "CustomsFeePct"),
        ("FX shock on foreign currencies", sh["fx_shock_pct"], PCT, "FxShock"),
        ("Minimum acceptable net margin", settings["min_margin"], PCT, "MinMargin"),
    ]
    r0 = fx_end + 2
    for i, (label, val, fmt, name) in enumerate(params):
        r = r0 + i
        st.cell(r, 1, label)
        c = st.cell(r, 2, val)
        c.fill, c.number_format = INPUT, fmt
        _define(wb, name, f"Settings!$B${r}")

    cr = r0 + len(params) + 1
    for j, h in enumerate(("Channel", "Fee % of price", "Fixed fee / unit"), start=1):
        c = st.cell(cr, j, h)
        c.font, c.fill = WHITE_B, HEAD
    for i, ch in enumerate(settings["channels"], start=cr + 1):
        st.cell(i, 1, ch["name"])
        a = st.cell(i, 2, ch["fee_pct"])
        b = st.cell(i, 3, ch["fixed_fee"])
        a.fill = b.fill = INPUT
        a.number_format, b.number_format = PCT, MONEY
    ch_end = cr + len(settings["channels"])
    _define(wb, "Channels", f"Settings!$A${cr + 1}:$C${ch_end}")
    st.column_dimensions["A"].width = 32
    st.column_dimensions["B"].width = 14
    st.column_dimensions["C"].width = 16

    # ---------- Costing
    ws = wb.create_sheet("Costing")
    last = len(products) + 1
    for j, (h, w, _, _) in enumerate(COLS, start=1):
        c = ws.cell(1, j, h)
        c.font, c.fill = WHITE_B, HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.row_dimensions[1].height = 32
    for i, p in enumerate(products, start=2):
        values = [p.sku, p.name, p.currency, p.unit_price, p.qty, p.unit_weight_kg,
                  p.duty_rate, p.channel, p.target_margin, p.market_price]
        for j, (_, _, fmt, tmpl) in enumerate(COLS, start=1):
            if tmpl is None:
                c = ws.cell(i, j, values[j - 1])
                c.fill = INPUT
            else:
                c = ws.cell(i, j, tmpl.format(r=i, last=last))
            if fmt:
                c.number_format = fmt
    t = last + 1
    ws.cell(t, 1, "TOTAL").font = BOLD
    for col in "EMNOPQRST":
        c = ws[f"{col}{t}"]
        c.value = f"=SUM({col}2:{col}{last})"
        c.font = BOLD
        c.number_format = "#,##0" if col == "E" else ("#,##0.0" if col == "N" else MONEY)
    ws.freeze_panes = "C2"
    ws.conditional_formatting.add(
        f"A2:AB{last}", FormulaRule(formula=[f'LEN($AB2)>0'], fill=RED))

    # ---------- Summary
    sm = wb.create_sheet("Summary", 0)
    sm["A1"] = "Container landed cost & pricing - summary (FICTITIOUS data)"
    sm["A1"].font = Font(bold=True, size=14)
    rows = [
        ("SKUs", f"=COUNTA(Costing!A2:A{last})", "0"),
        ("Units", f"=Costing!E{t}", "#,##0"),
        ("Goods (FOB)", f"=Costing!M{t}", MONEY),
        ("Freight", f"=Costing!O{t}", MONEY),
        ("Insurance", f"=Costing!P{t}", MONEY),
        ("Duty", f"=Costing!Q{t}", MONEY),
        ("Customs fee", f"=Costing!R{t}", MONEY),
        ("Broker", f"=Costing!S{t}", MONEY),
        ("Total landed cost", f"=Costing!T{t}", MONEY),
        ("Landed cost uplift over FOB", f"=Costing!T{t}/Costing!M{t}-1", PCT),
        ("Expected revenue (all units sold)", f"=SUMPRODUCT(Costing!Y2:Y{last},Costing!E2:E{last})", MONEY),
        ("Expected profit (after channel fees)", f"=SUMPRODUCT(Costing!AA2:AA{last},Costing!E2:E{last})", MONEY),
        ("SKUs below minimum margin", f'=COUNTIF(Costing!AB2:AB{last},"*LOW MARGIN*")', "0"),
        ("SKUs priced above market", f'=COUNTIF(Costing!AB2:AB{last},"*ABOVE MARKET*")', "0"),
    ]
    for i, (label, f, fmt) in enumerate(rows, start=3):
        sm.cell(i, 1, label)
        c = sm.cell(i, 2, f)
        c.number_format = fmt
        c.font = BOLD
    sm.column_dimensions["A"].width = 38
    sm.column_dimensions["B"].width = 18
    sm["A19"] = ("Try it: change the CNY rate or the FX shock on the Settings sheet "
                 "and watch landed costs, prices and flags update.")
    sm["A19"].font = Font(italic=True)

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
