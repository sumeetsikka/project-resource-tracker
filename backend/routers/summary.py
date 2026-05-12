"""
routers/summary.py — Portfolio summary endpoints.
Mounted at /api/summary in main.py.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from config import PROJECT_NAME, CONTRACT_LABEL, CURRENT_MONTH
from data_loader import get_store
from services.analytics import (
    compute_health_score, compute_eac, compute_spent_to_date,
    compute_total_budget, compute_total_eac, compute_headcount,
    get_all_months, get_fy, format_currency,
)

router = APIRouter()


@router.get("/")
async def kpi_summary():
    """Overall portfolio KPI summary."""
    try:
        store = get_store()
        total_budget = compute_total_budget(store)
        total_eac = compute_total_eac(store)
        variance = total_budget - total_eac
        spent = sum(compute_spent_to_date(ru_id, store) for ru_id in store.ru_ids)
        headcount = compute_headcount(store)

        # Aggregate health
        scores = []
        for ru_id in store.ru_ids:
            h = compute_health_score(ru_id, store)
            scores.append(h["score"])
        avg_health = round(sum(scores) / len(scores), 1) if scores else 0
        health_status = "green" if avg_health >= 75 else ("amber" if avg_health >= 50 else "red")

        return {
            "total_budget": round(total_budget, 2),
            "spent_to_date": round(spent, 2),
            "total_eac": round(total_eac, 2),
            "variance": round(variance, 2),
            "variance_pct": round(variance / total_budget * 100, 2) if total_budget else 0,
            "headcount": headcount,
            "health_score": avg_health,
            "health_status": health_status,
            "project_name": PROJECT_NAME,
            "contract_label": CONTRACT_LABEL,
            "current_month": CURRENT_MONTH,
            "active_workbook": store.current_file or "none",
            "ru_count": len(store.ru_ids),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/variance-trend")
async def variance_trend():
    """Monthly variance trend per RU."""
    try:
        store = get_store()
        all_months = get_all_months(store)
        cm = CURRENT_MONTH

        series = []
        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            summary_by_month = {ms.month: ms for ms in ru.monthly_summary}
            values = []
            for month in all_months:
                ms = summary_by_month.get(month)
                if ms:
                    values.append(round(ms.variance, 2))
                else:
                    b = store.baseline.get(ru_id, {}).get(month, 0)
                    values.append(round(b, 2))
            series.append({
                "ru_id": ru_id,
                "name": ru.name,
                "values": values,
            })

        return {"months": all_months, "series": series}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/fy-rollup")
async def fy_rollup():
    """FY-level rollup: budget, actuals, forecast, variance per RU."""
    try:
        store = get_store()
        all_months = get_all_months(store)
        cm = CURRENT_MONTH

        # Determine FYs from month range
        fys = sorted(set(get_fy(m) for m in all_months))

        rows = []
        portfolio_totals = {fy: {"budget": 0, "actuals": 0, "forecast": 0, "variance": 0}
                            for fy in fys}
        portfolio_total = {"budget": 0, "actuals": 0, "forecast": 0, "variance": 0, "eac": 0}

        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            fy_data = {}
            total_budget = 0
            total_eac = 0

            for fy in fys:
                fy_months = [m for m in all_months if get_fy(m) == fy]
                budget = sum(store.baseline.get(ru_id, {}).get(m, 0) for m in fy_months)

                # actuals = sum of past months
                actuals = 0
                forecast = 0
                for ms in ru.monthly_summary:
                    if get_fy(ms.month) == fy:
                        if ms.month < cm:
                            actuals += ms.actuals
                        else:
                            forecast += ms.eac

                variance = budget - (actuals + forecast)
                fy_data[fy] = {
                    "budget": round(budget, 2),
                    "actuals": round(actuals, 2),
                    "forecast": round(forecast, 2),
                    "eac": round(actuals + forecast, 2),
                    "variance": round(variance, 2),
                }
                total_budget += budget
                total_eac += actuals + forecast

                portfolio_totals[fy]["budget"] += budget
                portfolio_totals[fy]["actuals"] += actuals
                portfolio_totals[fy]["forecast"] += forecast
                portfolio_totals[fy]["variance"] += variance

            total_var = total_budget - total_eac
            portfolio_total["budget"] += total_budget
            portfolio_total["eac"] += total_eac
            portfolio_total["variance"] += total_var

            rows.append({
                "ru_id": ru_id,
                "name": ru.name,
                "fy_data": fy_data,
                "total": {
                    "budget": round(total_budget, 2),
                    "eac": round(total_eac, 2),
                    "variance": round(total_var, 2),
                },
            })

        return {
            "fys": fys,
            "rows": rows,
            "totals": {
                "by_fy": {fy: {k: round(v, 2) for k, v in d.items()}
                          for fy, d in portfolio_totals.items()},
                "total": {k: round(v, 2) for k, v in portfolio_total.items()},
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/period-comparison")
async def period_comparison(
    month1: Optional[str] = Query(None),
    month2: Optional[str] = Query(None),
):
    """Compare two months across all RUs."""
    try:
        store = get_store()
        all_months = get_all_months(store)
        cm = CURRENT_MONTH

        if not month1:
            # Default: 3 months ago
            from services.analytics import add_months
            month1 = add_months(cm, -3)
        if not month2:
            month2 = cm

        result = []
        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            summary_by_month = {ms.month: ms for ms in ru.monthly_summary}

            ms1 = summary_by_month.get(month1)
            ms2 = summary_by_month.get(month2)

            def _block(ms, m):
                if not ms:
                    return {"month": m, "value": 0, "actuals": 0, "eac": 0, "variance": 0, "baseline": 0}
                actuals = round(ms.actuals or 0, 2)
                eac = round(ms.eac or 0, 2)
                variance = round(ms.variance or 0, 2)
                value = actuals if m < cm else eac
                return {
                    "month": m,
                    "value": round(value, 2),
                    "actuals": actuals,
                    "eac": eac,
                    "variance": variance,
                    "baseline": round(ms.baseline or 0, 2),
                }

            b1 = _block(ms1, month1)
            b2 = _block(ms2, month2)

            result.append({
                "ru_id": ru_id,
                "name": ru.name,
                "month1": b1,
                "month2": b2,
                "delta": round(b2["value"] - b1["value"], 2),
                "delta_pct": round((b2["value"] - b1["value"]) / b1["value"] * 100, 1) if b1["value"] else 0,
            })

        return {"month1": month1, "month2": month2, "comparison": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/phase-breakdown")
async def phase_breakdown():
    """Costs grouped by phase."""
    try:
        store = get_store()
        cm = CURRENT_MONTH
        phase_costs: dict = {}

        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            phase = ru.phase or "Unknown"
            eac = compute_eac(ru_id, store)
            phase_costs[phase] = phase_costs.get(phase, 0) + eac

        total = sum(phase_costs.values())
        result = []
        for phase, cost in sorted(phase_costs.items(), key=lambda x: -x[1]):
            result.append({
                "phase": phase,
                "eac": round(cost, 2),
                "pct": round(cost / total * 100, 1) if total else 0,
            })

        return {"phases": result, "total_eac": round(total, 2)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
