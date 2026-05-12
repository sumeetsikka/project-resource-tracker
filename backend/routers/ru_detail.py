"""
routers/ru_detail.py — RU detail endpoints.
Mounted at /api/ru in main.py.
"""
from fastapi import APIRouter, HTTPException, Path
from config import CURRENT_MONTH
from data_loader import get_store
from services.analytics import (
    compute_health_score, compute_eac, compute_spent_to_date, get_all_months,
)

router = APIRouter()


@router.get("/list")
async def list_rus():
    """List all RUs with summary metrics."""
    try:
        store = get_store()
        cm = CURRENT_MONTH
        result = []

        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            health = compute_health_score(ru_id, store)
            eac = compute_eac(ru_id, store)
            spent = compute_spent_to_date(ru_id, store)
            variance = ru.total_budget - eac
            pct_complete = round(spent / ru.total_budget * 100, 1) if ru.total_budget else 0

            # Headcount: resources in this RU that are active
            headcount = sum(
                1 for res in store.resources.values()
                if res.ru_id == ru_id
                and res.status not in ("Vacancy", "TBD")
                and (not res.end_date or res.end_date >= cm)
                and (not res.start_date or res.start_date <= cm)
            )

            # Derive status from health
            status_map = {"green": "On Track", "amber": "At Risk", "red": "Over Budget"}
            status = status_map.get(health["status"], "Unknown")

            result.append({
                "ru_id": ru_id,
                "name": ru.name,
                "phase": ru.phase,
                "pm": ru.pm,
                "health_score": health["score"],
                "health_status": health["status"],
                "status": status,
                "total_budget": round(ru.total_budget, 2),
                "total_actuals": round(ru.total_actuals, 2),
                "total_forecast": round(ru.total_forecast, 2),
                "total_eac": round(eac, 2),
                "variance": round(variance, 2),
                "variance_pct": round(variance / ru.total_budget * 100, 1) if ru.total_budget else 0,
                "pct_complete": pct_complete,
                "headcount": headcount,
            })

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/detail/{ru_id}")
async def ru_detail(ru_id: str = Path(...)):
    """Full detail for one RU."""
    try:
        store = get_store()
        if ru_id not in store.ru_details:
            raise HTTPException(status_code=404, detail=f"RU {ru_id} not found")

        ru = store.ru_details[ru_id]
        health = compute_health_score(ru_id, store)
        eac = compute_eac(ru_id, store)
        spent = compute_spent_to_date(ru_id, store)

        monthly_summary = [
            {
                "month": ms.month,
                "baseline": round(ms.baseline, 2),
                "eac": round(ms.eac, 2),
                "actuals": round(ms.actuals, 2),
                "variance": round(ms.variance, 2),
            }
            for ms in ru.monthly_summary
        ]

        resources = []
        for eid in ru.resources:
            res = store.resources.get(eid)
            if not res:
                continue
            resources.append({
                "enterprise_id": res.enterprise_id,
                "name": res.name,
                "role": res.role,
                "level": res.level,
                "country": res.country,
                "lcr": res.lcr,
                "status": res.status,
                "start_date": res.start_date,
                "end_date": res.end_date,
            })

        return {
            "ru_id": ru_id,
            "name": ru.name,
            "phase": ru.phase,
            "pm": ru.pm,
            "total_budget": round(ru.total_budget, 2),
            "total_forecast": round(ru.total_forecast, 2),
            "total_actuals": round(ru.total_actuals, 2),
            "total_eac": round(eac, 2),
            "variance": round(ru.total_budget - eac, 2),
            "spent_to_date": round(spent, 2),
            "health": health,
            "fy_data": ru.fy_data,
            "monthly_summary": monthly_summary,
            "resources": resources,
            "headcount": len(resources),
            "baseline": store.baseline.get(ru_id, {}),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{ru_id}/resources")
async def ru_resources(ru_id: str = Path(...)):
    """Resources for a specific RU with aggregated hours/cost."""
    try:
        store = get_store()
        cm = CURRENT_MONTH

        if ru_id not in store.ru_details:
            raise HTTPException(status_code=404, detail=f"RU {ru_id} not found")

        result = []
        ru = store.ru_details[ru_id]
        for eid in ru.resources:
            res = store.resources.get(eid)
            if not res:
                continue
            total_hours = sum(res.monthly_hours.values())
            total_cost = sum(res.monthly_cost.values())
            result.append({
                "enterprise_id": res.enterprise_id,
                "name": res.name,
                "role": res.role,
                "level": res.level,
                "country": res.country,
                "lcr": res.lcr,
                "status": res.status,
                "start_date": res.start_date,
                "end_date": res.end_date,
                "monthly_hours_sum": round(total_hours, 1),
                "monthly_cost_sum": round(total_cost, 2),
            })

        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{ru_id}/monthly")
async def ru_monthly(ru_id: str = Path(...)):
    """Monthly breakdown for a specific RU."""
    try:
        store = get_store()
        cm = CURRENT_MONTH

        if ru_id not in store.ru_details:
            raise HTTPException(status_code=404, detail=f"RU {ru_id} not found")

        ru = store.ru_details[ru_id]
        all_months = get_all_months(store)
        summary_by_month = {ms.month: ms for ms in ru.monthly_summary}
        baseline_data = store.baseline.get(ru_id, {})

        result = []
        for month in all_months:
            ms = summary_by_month.get(month)
            baseline = baseline_data.get(month, 0)
            if ms:
                actuals = ms.actuals if month < cm else 0
                forecast = ms.eac if month >= cm else 0
                eac = ms.actuals + ms.eac if month >= cm else ms.actuals
                variance = ms.variance
            else:
                actuals = 0
                forecast = baseline if month >= cm else 0
                eac = forecast
                variance = baseline - eac

            result.append({
                "month": month,
                "baseline": round(baseline, 2),
                "eac": round(eac, 2),
                "actuals": round(actuals, 2),
                "forecast": round(forecast, 2),
                "variance": round(variance, 2),
            })

        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
