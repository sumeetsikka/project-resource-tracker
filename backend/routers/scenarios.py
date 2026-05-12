"""
routers/scenarios.py — Scenario planning endpoints.
Mounted at /api/scenarios in main.py.
"""
from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel
from typing import List, Optional

from data_loader import get_store
from services.scenario_engine import calculate_scenario, calculate_transfer_preview
from services.scenario_store import save_scenario, get_scenarios, get_scenario, delete_scenario
from services.analytics import is_subcontractor

router = APIRouter()


class ScenarioChange(BaseModel):
    action: str  # add | remove | rate_change
    enterprise_id: Optional[str] = None
    role: Optional[str] = None
    level: Optional[str] = None
    lcr: Optional[float] = None
    months: Optional[float] = None
    start_month: Optional[str] = None
    end_month: Optional[str] = None


class ScenarioCalculateRequest(BaseModel):
    ru_id: str
    changes: List[ScenarioChange]


class ScenarioSaveRequest(BaseModel):
    name: str
    description: Optional[str] = ""
    ru_id: str
    changes: List[dict]


class ScenarioCompareRequest(BaseModel):
    scenario_ids: List[str]


class TransferPreviewRequest(BaseModel):
    from_ru_id: str
    to_ru_id: str
    amount: float


@router.post("/calculate")
async def calculate(req: ScenarioCalculateRequest):
    """Calculate the financial impact of scenario changes."""
    try:
        store = get_store()
        changes = [c.model_dump() for c in req.changes]
        result = calculate_scenario(req.ru_id, changes, store)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/save")
async def save(req: ScenarioSaveRequest):
    """Save a scenario."""
    try:
        store = get_store()
        # Validate RU
        if req.ru_id not in store.ru_ids:
            raise HTTPException(status_code=404, detail=f"RU {req.ru_id} not found")

        # Pre-calculate before saving
        result = calculate_scenario(req.ru_id, req.changes, store)

        scenario = {
            "name": req.name,
            "description": req.description,
            "ru_id": req.ru_id,
            "changes": req.changes,
            "calculated": result,
        }
        saved = save_scenario(scenario)
        return saved
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/saved")
async def list_saved():
    """List all saved scenarios."""
    try:
        return get_scenarios()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/saved/{scenario_id}")
async def get_saved(scenario_id: str = Path(...)):
    """Get a specific saved scenario."""
    try:
        s = get_scenario(scenario_id)
        if not s:
            raise HTTPException(status_code=404, detail="Scenario not found")
        return s
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/saved/{scenario_id}")
async def delete_saved(scenario_id: str = Path(...)):
    """Delete a saved scenario."""
    try:
        deleted = delete_scenario(scenario_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Scenario not found")
        return {"deleted": True, "id": scenario_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/compare")
async def compare(req: ScenarioCompareRequest):
    """Side-by-side comparison of multiple scenarios."""
    try:
        results = []
        for sid in req.scenario_ids:
            s = get_scenario(sid)
            if s:
                results.append({
                    "id": sid,
                    "name": s.get("name", ""),
                    "ru_id": s.get("ru_id", ""),
                    "description": s.get("description", ""),
                    "calculated": s.get("calculated", {}),
                    "created_at": s.get("created_at", ""),
                })
            else:
                results.append({"id": sid, "error": "not found"})
        return {"scenarios": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/transfer-preview")
async def transfer_preview(req: TransferPreviewRequest):
    """Preview a budget transfer between two RUs."""
    try:
        store = get_store()
        result = calculate_transfer_preview(req.from_ru_id, req.to_ru_id, req.amount, store)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ru-resources/{ru_id}")
async def ru_resources(ru_id: str = Path(...)):
    """Current resources for scenario builder (exclude subcontractors from roll-off options)."""
    try:
        store = get_store()
        if ru_id not in store.ru_details:
            raise HTTPException(status_code=404, detail=f"RU {ru_id} not found")

        cm = "2026-04"
        resources = []
        for res in store.resources.values():
            if res.ru_id != ru_id:
                continue
            resources.append({
                "enterprise_id": res.enterprise_id,
                "name": res.name,
                "role": res.role,
                "level": res.level,
                "lcr": res.lcr,
                "status": res.status,
                "end_date": res.end_date,
                "is_subcontractor": is_subcontractor(res),
                "can_be_removed": not is_subcontractor(res),
                "future_cost": round(
                    sum(v for m, v in res.monthly_cost.items() if m >= cm), 2
                ),
            })

        return resources
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
