# Reconciliation: Python engine vs real Microsoft Excel

Workbook recalculated by Excel 16.0 through COM (`scripts/excel_read.ps1`), then compared field by field with `landed.engine`. Tolerance: 0.005 USD on money, 0.00005 on margins. FICTITIOUS demo data.

## Base FX

- SKUs: 25; checks: 125; mismatches: 0
- Largest numeric difference: 0.00e+00
- SKUs flagged: 4

| SKU | Landed unit | List price | Net margin | Flags |
|---|---:|---:|---:|---|
| SKU-001 | 15.49 | 23.99 | 31.3% |  |
| SKU-002 | 14.88 | 21.99 | 32.3% |  |
| SKU-003 | 13.89 | 28.99 | 25.2% |  |
| SKU-004 | 6.30 | 11.99 | 42.1% |  |
| SKU-005 | 7.16 | 9.99 | 28.4% |  |
| SKU-006 | 10.56 | 31.99 | 41.2% | ABOVE MARKET |
| SKU-007 | 11.89 | 21.99 | 41.7% |  |
| SKU-008 | 9.41 | 13.99 | 32.7% |  |
| SKU-009 | 5.45 | 14.99 | 25.6% |  |
| SKU-010 | 5.04 | 7.99 | 30.3% |  |
| SKU-011 | 3.14 | 4.99 | 37.1% |  |
| SKU-012 | 8.30 | 23.99 | 36.0% | ABOVE MARKET |
| SKU-013 | 4.76 | 7.99 | 33.8% |  |
| SKU-014 | 10.89 | 15.99 | 31.9% |  |
| SKU-015 | 6.53 | 19.99 | 35.1% |  |
| SKU-016 | 2.59 | 4.99 | 39.2% |  |
| SKU-017 | 16.09 | 26.99 | 40.4% |  |
| SKU-018 | 10.41 | 30.99 | 40.3% | ABOVE MARKET |
| SKU-019 | 4.49 | 7.99 | 37.2% |  |
| SKU-020 | 14.17 | 18.99 | 25.4% |  |
| SKU-021 | 3.67 | 14.99 | 37.5% | ABOVE MARKET |
| SKU-022 | 6.67 | 12.99 | 43.4% |  |
| SKU-023 | 6.72 | 11.99 | 43.9% |  |
| SKU-024 | 9.92 | 26.99 | 35.5% |  |
| SKU-025 | 12.20 | 21.99 | 40.3% |  |

## FX shock +10% (set in Excel)

- SKUs: 25; checks: 125; mismatches: 0
- Largest numeric difference: 0.00e+00
- SKUs flagged: 6

## Excel summary sheet (base FX)

- SKUs: 25
- Units: 9600
- Goods (FOB): 73,032.54
- Freight: 4850
- Insurance: 365.16
- Duty: 3,876.35
- Customs fee: 252.98
- Broker: 395.00
- Total landed cost: 82,772.03
- Landed cost uplift over FOB: 0.13
- Expected revenue (all units sold): 165254
- Expected profit (after channel fees): 56,695.90
- SKUs below minimum margin: 0
- SKUs priced above market: 4

**Result: PASS** (0 mismatches).
