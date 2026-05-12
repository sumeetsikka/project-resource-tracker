# Project Resource & Forecast Tracker

A generic, white-label web app for tracking project resources, costs, and forecasts. Built so any Accenture / SDC project team can drop in their own Excel workbook and start analysing their portfolio — without code changes.

**Tagline:** *adapt to your project by editing `backend/config.py` and uploading your workbook.*

---

## Quick start

```bash
# Backend (FastAPI on :8042)
cd backend
pip install -r requirements.txt
python main.py
# → http://localhost:8042         (root)
# → http://localhost:8042/docs    (Swagger UI)

# Frontend (Next.js on :3042) — in a second terminal
cd frontend
npm install
npm run dev
# → http://localhost:3042
```

On first run the backend auto-generates `backend/data/Sample Resource Tracker.xlsm` with realistic synthetic data (5 RUs, 80 resources, 48 months of actuals + forecast).

To regenerate with a different number of RUs:
```bash
curl -X POST "http://localhost:8042/api/sample/regenerate?rus=10"
```
or click **Regenerate Sample Data** on the dashboard.

---

## Tech stack

- **Backend:** Python 3.11+ · FastAPI · uvicorn · openpyxl · pandas · reportlab · python-pptx · Faker
- **Frontend:** Next.js 16 (App Router) · TypeScript · Tailwind CSS · Recharts · lucide-react
- **Cross-platform:** Windows file locks (`msvcrt`) on Win, `fcntl` on Unix/Mac

---

## Pages (24 total)

**Top-level**
- `/` Dashboard — KPI cards, RU Performance Matrix, Top Movers, Cost by Category, Upcoming Roll-offs
- `/traffic-light` — RU grid coloured by health score
- `/fy-rollup` — multi-year budget / actuals / forecast / variance per RU
- `/resources` — full resource table with filters + cross-RU expansion
- `/scenarios` — what-if calculator with save/load
- `/cost-calculator` — quick role-based cost estimator
- `/forecast-input` — edit forecast hours per resource per month

**Workforce**
- `/roll-schedule` · `/role-gaps` · `/vacancies` · `/resource-matrix` · `/timeline`

**Analysis**
- `/period-comparison` · `/forecast-accuracy` · `/rate-card` · `/compare` · `/variance-analysis` · `/dependencies` · `/org`

**Tools**
- `/optimizer` (subcontractors never recommended for roll-off) · `/bulk-forecast` · `/projections` · `/budget-transfer`

**Drill-in**
- `/ru/[ruId]` — per-RU monthly chart, resource list, threaded commentary

---

## Customising for your project

Edit **`backend/config.py`** only — that's the single point of customisation:

```python
PROJECT_NAME    = "Your Project"
CONTRACT_LABEL  = "Your Contract · FY24-FY27"
PROJECT_ID      = "PRJ"
CURRENT_MONTH   = "2026-04"   # or env CURRENT_MONTH
RU_SHEETS       = ["RU001", "RU002", ...]
ORG_PEERS       = [...]       # your org tree
SECONDED_TEAM   = [...]       # dotted-line members
```

Then drop your Excel workbook into `backend/data/` and click **Upload Workbook** on the dashboard, or restart the backend.

See [`WORKBOOK_TEMPLATE_SPEC.md`](./WORKBOOK_TEMPLATE_SPEC.md) for the workbook schema your data file must follow.

---

## Health score formula

```
score = 0.4 * variance_component
      + 0.3 * burn_rate_component
      + 0.3 * consistency_component

green:  score >= 75
amber:  50 <= score < 75
red:    score < 50
```

- `variance_component` — 100 minus the absolute variance% × 200 (clamped 0–100)
- `burn_rate_component` — penalises spend tracking far from plan, given % time elapsed
- `consistency_component` — based on MAPE of past actuals vs baseline

---

## Critical analytics rules

- MAPE compares `EAC` vs `Baseline` (never `hours × LCR` — that's a circular reference)
- Vacancies filter: `forecast_start >= current_month` (no historical TBDs)
- Rate-card analysis uses **future hours only**
- Over-allocation threshold: > 105%
- Budget Consumption bar uses `spent_to_date`, not `total_eac`
- Subcontractors are flagged but **never** auto-recommended for roll-off

---

## Project structure

```
project-resource-tracker/
├── backend/
│   ├── main.py               # FastAPI app, port 8042
│   ├── config.py             # SINGLE point of customisation
│   ├── seed_sample_data.py   # generates Sample Resource Tracker.xlsm
│   ├── data_loader.py        # Excel → in-memory DataStore
│   ├── routers/              # summary, ru_detail, resources, scenarios,
│   │                         # forecasting, insights, commentary,
│   │                         # search, export, org
│   ├── services/             # analytics, insights_engine, forecasting,
│   │                         # scenario_engine, pdf_generator, pptx_generator,
│   │                         # scenario_store, commentary_store
│   └── data/                 # workbooks land here (gitignored)
└── frontend/
    ├── src/app/              # 24 pages (App Router)
    ├── src/components/       # Sidebar, KPICard, HealthBadge, EmptyState
    └── src/lib/api.ts        # typed API client
```
