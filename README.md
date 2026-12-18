# Import landed cost & selling price in Excel (with an AI assistant that never does the math)

![25 SKUs, 250/250 checks match real Excel, cost breakdown and flagged prices](assets/cover.png)

**From supplier price in CNY or EUR to a shelf price per sales channel, for every SKU in a container, in one Excel workbook that recalculates when the exchange rate moves.**

All data here is **fictitious**. Duty rates and fees are examples, not real tariffs.

## The problem

An importer buys 25 products from suppliers in China and Europe. The supplier price is only part of the cost: freight, insurance, duty, customs fees and the broker all land on top, and they must be split fairly across products (freight by weight, broker by value). Then each product needs a price that still leaves the target margin after Amazon, Shopify or wholesale fees. People usually do this in a spreadsheet full of pasted values, and when the yuan moves 5% nobody knows which prices are now losing money. Asking ChatGPT to "calculate the prices" gives confident numbers with arithmetic slips.

## The solution

| Piece | What it does |
|---|---|
| `out/landed-cost-pricing.xlsx` | Master workbook. **Every computed cell is a live formula** (named ranges `FX`, `Channels`, `Freight`, `FxShock`, ...). Yellow cells are inputs. Works in Excel 2010+ and Google Sheets (no FILTER/LET/XLOOKUP). |
| `landed/engine.py` | The same model in Python: batch pricing, CSV/JSON export, tests. |
| `ai/project-instructions.md` | Instructions for a ChatGPT Project or Claude Project: it reads the workbook, explains each price by its parts, proposes options for flagged SKUs and drafts supplier emails, but **quotes numbers from the cells instead of computing them**. |
| `eval/reconciliation.md` | Proof that the workbook and the engine agree, recalculated by real Microsoft Excel. |

### The model

```
FOB unit (USD)   = supplier price x FX rate x (1 + FX shock)
Landed line      = line FOB + freight (by kg) + insurance % + duty % + customs fee % + broker (by value)
Landed unit      = landed line / qty
Target price     = (landed unit + channel fixed fee) / (1 - channel fee % - target margin)
List price       = smallest X.99 >= target price
Net margin       = (price - price x fee % - fixed fee - landed unit) / price
Flags            = LOW MARGIN (below the minimum)  |  ABOVE MARKET (above the competitor price)
```

## Proof

- **25 hand-checked test cases** (`tests/test_cases.py`): rounding to .99 (including the float trap where 12.99 + 0.01 becomes 13.000000000000002), margin and fee edge cases, weight and value allocation, FX shock, customs fee, flags, and bad inputs. Each expected value has its arithmetic written next to it. Plus 3 property tests on the demo container (every dollar of freight and broker allocated, rounding never lowers the margin, every price ends in .99). `28 passed`.
- **Reconciliation with real Excel** (`scripts/excel_read.ps1` + `scripts/reconcile.py`): the workbook is opened in Microsoft Excel through COM, fully recalculated, read back and compared with the engine on 25 SKUs x 5 fields. Then the FX shock cell is set to +10% *inside Excel* and the comparison runs again. **250 of 250 checks match, largest difference 0.** Base: 4 SKUs flagged above market; with the +10% shock: 6.

## Run it

```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
python scripts/make_demo_data.py          # fictitious 25-SKU container
python -m landed                          # out/pricing.csv, pricing.json, landed-cost-pricing.xlsx
python -m pytest -q                       # 28 passed
powershell -File scripts/excel_read.ps1 -Xlsx out/landed-cost-pricing.xlsx -Out eval/excel_values.json
python scripts/reconcile.py               # PASS, writes eval/reconciliation.md
```

## Adapting it to a real business

Replace `data/products.csv` and `data/settings.json` (or type straight into the yellow cells). Typical additions: per-SKU HTS codes and duty lookup, several containers, landed cost history per shipment, Incoterms other than FOB, VAT/GST for non-US imports, and a Google Sheets version with an Apps Script button.

Built by **Caio B. · AI Automation**. Need this for your own catalogue? [Upwork](https://www.upwork.com/freelancers/~01975cca92b38f6d58) · [GitHub](https://github.com/DimbaPride)

MIT license.

**Fixed price:** [a pricing and margin spreadsheet with live formulas and AI answers, from US$79 on Upwork](https://www.upwork.com/services/product/development-it-a-pricing-and-margin-spreadsheet-with-live-formulas-and-ai-answers-2133902747753729003).
