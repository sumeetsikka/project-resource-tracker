# Workbook Template Specification

This document describes the exact Excel workbook schema expected by the Project Resource & Forecast Tracker app. Create your workbook to match this spec, then upload it via the Dashboard.

---

## File format

- Accept: `.xlsx` or `.xlsm`
- Save as `.xlsx` for maximum compatibility (`.xlsm` also works but macros are ignored)

---

## Sheet 1 — `Summary`

One row per RU (resource unit / work package), with a **`Total`** row as the last data row.

| Column | Header | Example | Notes |
|--------|--------|---------|-------|
| A | `RU ID` | `RU001` | Must match corresponding per-RU sheet tab name |
| B | `Total Variance` | `-825000` | `Budget − EAC` (negative = over budget) |
| C | `Actuals+Forecast` | `12750000` | Total EAC |
| D | `Total Budget` | `12000000` | Approved contract budget |
| E | `FY1 Variance` | `120000` | |
| F | `FY1 Actuals` | `3100000` | |
| G | `FY1 Budget` | `3000000` | |
| H | `FY2 Variance` | `-45000` | |
| I | `FY2 Actuals` | `3545000` | |
| J | `FY2 Budget` | `3500000` | |
| K | `FY3 Variance` | | |
| L | `FY3 Actuals` | | |
| M | `FY3 Budget` | | |
| N | `FY4 Variance` | | |
| O | `FY4 Actuals` | | |
| P | `FY4 Budget` | | |

**FY convention:** Accenture fiscal year starts **September 1**.  
- FY2024 = Sep 2023 – Aug 2024  
- FY2025 = Sep 2024 – Aug 2025  
- etc.

---

## Sheet 2 — `Baseline`

Month-by-month baseline (plan) budget per RU.

| Column | Header | Example |
|--------|--------|---------|
| A | `RU ID` | `RU001` |
| B+ | `YYYY-MM` per month | `2023-09`, `2023-10`, … |

Each cell value is the **monthly baseline budget** in dollars for that RU.

---

## Sheet 3 — `Resource Roster`

Master list of all resources (employees, contractors, vacancies).

| Column | Header | Notes |
|--------|--------|-------|
| A | `Enterprise ID` | Unique identifier, e.g. `JSMITH` |
| B | `Name` | Full name |
| C | `Role` | Job title |
| D | `Level` | Accenture level, e.g. `6-Analyst`, `4-Manager` |
| E | `Country` | Two-letter code: `AU`, `IN`, `PH`, `US` |
| F | `LCR ($/hr)` | Labour cost rate per hour |
| G | `Status` | One of: `Active`, `Rolling Off`, `Vacancy`, `TBD`, `Active-SC` |
| H | `Start Date` | `YYYY-MM` format |
| I | `End Date` | `YYYY-MM` format |

**Status values:**
- `Active` — currently engaged, no planned end date
- `Rolling Off` — engaged but end date is within next 12 months
- `Vacancy` — position approved but not yet filled; `Start Date` = projected fill date
- `TBD` — role not yet defined; treated like Vacancy
- `Active-SC` — subcontractor (shown with SC badge; **never recommended for roll-off**)

---

## Sheet 4 — `Actual Payroll`

Actual hours and costs per resource per month.

| Column | Header | Notes |
|--------|--------|-------|
| A | `RU ID` | |
| B | `Phase` | `Build`, `Run`, `Plan`, `Stabilize` |
| C | `Enterprise ID` | Must match Roster |
| D+ | `YYYY-MM` (hours) | Actual hours for that month |
| E+ | `YYYY-MM_cost` | Actual cost for that month |

For each month, there are **two columns**: one for hours (`2025-01`) and one for cost (`2025-01_cost`).

---

## Sheet 5 — `Approved Changes`

Change requests / budget adjustments.

| Column | Header |
|--------|--------|
| A | `Change ID` |
| B | `RU ID` |
| C | `Description` |
| D | `Cost Impact` |
| E | `Approved Date` (`YYYY-MM`) |

---

## Sheets 6+ — Per-RU Detail Sheets (`RU001`, `RU002`, …)

Each sheet must be **named exactly** after its RU ID (e.g. `RU001`).  
Tab names must also appear in `RU ID` column of the Summary sheet.

### Header block (rows 1–15)

| Row | Column A | Column B |
|-----|---------|---------|
| 1 | `RU ID` | `RU001` |
| 2 | `Name` | `Platform Modernization` |
| 3 | `Phase` | `Build` |
| 4 | `Project Manager` | `Alice Chen` |
| 5 | `Total Budget` | `12000000` |
| 6 | `Total Forecast` | `11500000` |
| 7 | `Variance` | `500000` |
| 8 | `FY2024 Budget` | `3000000` |
| 9 | `FY2024 Actuals` | `2900000` |
| 10 | `FY2024 Forecast` | `0` |
| 11 | `FY2025 Budget` | `3500000` |
| 12 | `FY2025 Actuals` | `3600000` |
| 13 | `FY2025 Forecast` | `0` |
| 14 | `FY2026 Budget` | `3000000` |
| 15 | `FY2026 Forecast` | `2900000` |

### Resources block (starts row 17)

Row 17 is the **header row**:

| Enterprise ID | Name | Role | Level | Country | LCR ($/hr) | 2023-09 | 2023-10 | … |

Rows 18+ are one row per resource assigned to this RU.  
Columns from column 7 onward are monthly **hours** (not costs).

### Monthly summary block

After the resources block (leave at least 2 blank rows), add the monthly summary:

| Month | Baseline | EAC | Actuals | Variance |
|-------|----------|-----|---------|---------|
| 2023-09 | 250000 | 248000 | 248000 | 2000 |
| … | | | | |

---

## Supported tab name patterns

In addition to `RU001`–`RU005`, the app also recognises tabs matching:
- `NSSR*` — e.g. `NSSR-001`, `NSSR-Performance`
- `TP*` — e.g. `TP001`, `TPBase`

These are treated as additional RUs automatically.

---

## Customising for your project

Edit **`backend/config.py`** to adapt the app to your project:

```python
PROJECT_NAME    = "My Project Resource Tracker"
CONTRACT_LABEL  = "Contract ABC · FY25-FY28"
PROJECT_ID      = "ABC"
CURRENT_MONTH   = "2026-04"   # or set env var CURRENT_MONTH
RU_SHEETS       = ["RU001", "RU002", "RU003"]   # list your RU tab names
```

No other file needs to change.

---

## Generating a sample workbook

```bash
cd backend
python seed_sample_data.py --rus 5 --start-fy 2024 --num-fys 4 --seed 42
# Output: data/Sample Resource Tracker.xlsm
```

Options:
- `--rus N` — number of RUs (3 to 20)
- `--start-fy YYYY` — first fiscal year
- `--num-fys N` — number of fiscal years (default 4)
- `--seed N` — random seed for reproducibility

You can also regenerate from the app's Dashboard by clicking **Regenerate Sample Data**.
