"""
routers/forecasting.py — Forecast endpoints.
Mounted at /api/forecast in main.py.
"""
import csv
import io
from fastapi import APIRouter, HTTPException, Path
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional

from config import CURRENT_MONTH
from data_loader import get_store
from services.forecasting import (
    get_forecast_for_ru, compute_forecast_accuracy,
    compute_utilization, project_eac_to_end,
)
from services.analytics import get_all_months

router = APIRouter()


class ForecastAdjustment(BaseModel):
    enterprise_id: str
    month: str
    hours: float


class ForecastPreviewRequest(BaseModel):
    ru_id: str
    adjustments: List[ForecastAdjustment]


class BulkPreviewRequest(BaseModel):
    adjustments: List[ForecastAdjustment]


class ForecastVersionRequest(BaseModel):
    ru_id: str
    month: str
    data: dict
    version_name: str


@router.get("/portfolio")
async def portfolio_forecast():
    """Forecast data for all RUs."""
    try:
        store = get_store()
        result = []
        for ru_id in store.ru_ids:
            result.append(get_forecast_for_ru(ru_id, store))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/utilization")
async def utilization():
    """Utilization % per month."""
    try:
        store = get_store()
        return compute_utilization(store)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accuracy")
async def forecast_accuracy():
    """Forecast accuracy (MAPE) per RU."""
    try:
        store = get_store()
        return compute_forecast_accuracy(store)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/preview")
async def preview_forecast(req: ForecastPreviewRequest):
    """Preview EAC impact of hour adjustments for one RU."""
    try:
        store = get_store()
        cm = CURRENT_MONTH

        # Start from current forecast
        base = get_forecast_for_ru(req.ru_id, store)
        all_months = base["months"]
        forecast = list(base["forecast"])

        # Apply adjustments
        for adj in req.adjustments:
            if adj.month in all_months:
                idx = all_months.index(adj.month)
                res = store.resources.get(adj.enterprise_id)
                lcr = res.lcr if res else 120.0
                delta_cost = adj.hours * lcr
                forecast[idx] = forecast[idx] + delta_cost

        actuals = base["actuals"]
        new_eac = sum(a for a in actuals if a) + sum(f for f in forecast if f)

        return {
            "ru_id": req.ru_id,
            "months": all_months,
            "original_forecast": base["forecast"],
            "adjusted_forecast": forecast,
            "original_eac": base["eac"],
            "adjusted_eac": round(new_eac, 2),
            "delta_eac": round(new_eac - base["eac"], 2),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bulk-preview")
async def bulk_preview(req: BulkPreviewRequest):
    """Preview forecast adjustments across multiple RUs."""
    try:
        store = get_store()
        # Group by RU
        by_ru: dict = {}
        for adj in req.adjustments:
            res = store.resources.get(adj.enterprise_id)
            if res and res.ru_id:
                by_ru.setdefault(res.ru_id, []).append(adj)

        results = []
        for ru_id, adjs in by_ru.items():
            base = get_forecast_for_ru(ru_id, store)
            all_months = base["months"]
            forecast = list(base["forecast"])
            for adj in adjs:
                if adj.month in all_months:
                    idx = all_months.index(adj.month)
                    res = store.resources.get(adj.enterprise_id)
                    lcr = res.lcr if res else 120.0
                    forecast[idx] += adj.hours * lcr
            new_eac = sum(a for a in base["actuals"] if a) + sum(f for f in forecast if f)
            results.append({
                "ru_id": ru_id,
                "original_eac": base["eac"],
                "adjusted_eac": round(new_eac, 2),
                "delta": round(new_eac - base["eac"], 2),
            })

        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/contract-countdown")
async def contract_countdown():
    """Contract countdown: months remaining, cumulative burn."""
    try:
        store = get_store()
        return project_eac_to_end(store)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/confidence")
async def confidence_intervals():
    """Forecast confidence intervals based on historical variance."""
    try:
        store = get_store()
        cm = CURRENT_MONTH
        result = []

        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            past = [ms for ms in ru.monthly_summary if ms.month < cm and ms.baseline > 0]

            if past:
                variances = [abs(ms.actuals - ms.baseline) / ms.baseline for ms in past]
                avg_var = sum(variances) / len(variances)
            else:
                avg_var = 0.1

            from services.analytics import compute_eac
            eac = compute_eac(ru_id, store)
            result.append({
                "ru_id": ru_id,
                "name": ru.name,
                "eac": round(eac, 2),
                "confidence_80_low": round(eac * (1 - avg_var * 1.28), 2),
                "confidence_80_high": round(eac * (1 + avg_var * 1.28), 2),
                "confidence_95_low": round(eac * (1 - avg_var * 1.96), 2),
                "confidence_95_high": round(eac * (1 + avg_var * 1.96), 2),
                "historical_variance_pct": round(avg_var * 100, 2),
            })

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/forecast-versions/save")
async def save_forecast_version(req: ForecastVersionRequest):
    """Save a forecast version snapshot."""
    try:
        import json
        import os
        import uuid
        from datetime import datetime

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        versions_file = os.path.join(base_dir, "data", "forecast_versions.json")

        existing = []
        if os.path.exists(versions_file):
            with open(versions_file, "r") as f:
                try:
                    existing = json.load(f)
                except Exception:
                    existing = []

        version = {
            "id": str(uuid.uuid4()),
            "ru_id": req.ru_id,
            "month": req.month,
            "version_name": req.version_name,
            "data": req.data,
            "saved_at": datetime.utcnow().isoformat(),
        }
        existing.append(version)

        with open(versions_file, "w") as f:
            json.dump(existing, f, indent=2)

        return version
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export")
async def export_forecast():
    """Export forecast as CSV."""
    try:
        store = get_store()
        all_months = get_all_months(store)
        cm = CURRENT_MONTH

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["RU ID", "Name", "Month", "Type", "Value"])

        for ru_id in store.ru_ids:
            fc = get_forecast_for_ru(ru_id, store)
            name = fc["name"]
            for i, month in enumerate(all_months):
                baseline = fc["baseline"][i] if i < len(fc["baseline"]) else 0
                actuals = fc["actuals"][i] if i < len(fc["actuals"]) else 0
                forecast = fc["forecast"][i] if i < len(fc["forecast"]) else 0
                writer.writerow([ru_id, name, month, "baseline", round(baseline, 2)])
                if actuals:
                    writer.writerow([ru_id, name, month, "actuals", round(actuals, 2)])
                if forecast:
                    writer.writerow([ru_id, name, month, "forecast", round(forecast, 2)])

        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=forecast_export.csv"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# NOTE: This wildcard route MUST come last to avoid shadowing specific routes above.
@router.get("/{ru_id}")
async def ru_forecast(ru_id: str = Path(...)):
    """Forecast data for a single RU."""
    try:
        store = get_store()
        if ru_id not in store.ru_ids:
            raise HTTPException(status_code=404, detail=f"RU {ru_id} not found")
        return get_forecast_for_ru(ru_id, store)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
