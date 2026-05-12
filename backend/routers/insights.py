"""
routers/insights.py — Insights endpoints.
Mounted at /api/insights in main.py.
"""
from fastapi import APIRouter, HTTPException, Path

from data_loader import get_store
from services.analytics import compute_health_score
from services.insights_engine import (
    generate_portfolio_insights, generate_ru_insights,
    detect_anomalies, check_data_quality, generate_narrative,
)

router = APIRouter()


@router.get("/portfolio")
async def portfolio_insights():
    """Overall portfolio insights."""
    try:
        store = get_store()
        return generate_portfolio_insights(store)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health-scores")
async def health_scores():
    """Health scores for all RUs with component breakdown."""
    try:
        store = get_store()
        result = []
        for ru_id in store.ru_ids:
            h = compute_health_score(ru_id, store)
            name = store.ru_details[ru_id].name if ru_id in store.ru_details else ru_id
            result.append({
                "ru_id": ru_id,
                "name": name,
                "health_score": h["score"],
                "status": h["status"],
                "components": {
                    "variance_component": h["variance_component"],
                    "burn_rate_component": h["burn_rate_component"],
                    "consistency_component": h["consistency_component"],
                },
            })
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/narrative")
async def narrative():
    """AI-style narrative summary (pure data logic, no LLM)."""
    try:
        store = get_store()
        text = generate_narrative(store)
        return {"narrative": text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/anomalies")
async def anomalies():
    """Detected data anomalies."""
    try:
        store = get_store()
        return detect_anomalies(store)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/data-quality")
async def data_quality():
    """Data quality issues."""
    try:
        store = get_store()
        return check_data_quality(store)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/compare")
async def compare_insights():
    """Cross-RU comparison insights."""
    try:
        store = get_store()
        from services.analytics import compute_eac, compute_spent_to_date

        rows = []
        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            h = compute_health_score(ru_id, store)
            eac = compute_eac(ru_id, store)
            budget = ru.total_budget
            variance_pct = (budget - eac) / budget * 100 if budget else 0
            spent = compute_spent_to_date(ru_id, store)
            pct_spent = spent / budget * 100 if budget else 0

            rows.append({
                "ru_id": ru_id,
                "name": ru.name,
                "health_score": h["score"],
                "health_status": h["status"],
                "budget": round(budget, 2),
                "eac": round(eac, 2),
                "variance_pct": round(variance_pct, 1),
                "pct_spent": round(pct_spent, 1),
                "headcount": sum(1 for r in store.resources.values() if r.ru_id == ru_id),
            })

        # Rank by health
        rows.sort(key=lambda x: x["health_score"])
        return {"comparison": rows}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{ru_id}")
async def ru_insights(ru_id: str = Path(...)):
    """Insights for a specific RU."""
    try:
        store = get_store()
        return generate_ru_insights(ru_id, store)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
