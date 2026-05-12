"""
main.py — FastAPI application entry point.
Port: 8042
"""
import os
import sys
import shutil
from datetime import datetime
from typing import Optional

import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import PROJECT_NAME, CONTRACT_LABEL, DEFAULT_FILE_PATHS, CURRENT_MONTH
from data_loader import load_workbook, get_store, store, reload

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title=PROJECT_NAME,
    description="Project Resource & Forecast Tracker API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3042",
        "http://localhost:3000",
        "http://127.0.0.1:3042",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Mount routers
# ---------------------------------------------------------------------------
from routers import summary, ru_detail, resources, scenarios, forecasting, insights, commentary, search, export, org

app.include_router(summary.router,    prefix="/api/summary",    tags=["summary"])
app.include_router(ru_detail.router,  prefix="/api/ru",         tags=["ru"])
app.include_router(resources.router,  prefix="/api/resources",  tags=["resources"])
app.include_router(scenarios.router,  prefix="/api/scenarios",  tags=["scenarios"])
app.include_router(forecasting.router,prefix="/api/forecast",   tags=["forecast"])
app.include_router(insights.router,   prefix="/api/insights",   tags=["insights"])
app.include_router(commentary.router, prefix="/api/commentary", tags=["commentary"])
app.include_router(search.router,     prefix="/api/search",     tags=["search"])
app.include_router(export.router,     prefix="/api/export",     tags=["export"])
app.include_router(org.router,        prefix="/api/org",        tags=["org"])

# ---------------------------------------------------------------------------
# Pydantic models for inline endpoints
# ---------------------------------------------------------------------------

class ProjectSwitchRequest(BaseModel):
    file_path: str


class RegenerateSampleRequest(BaseModel):
    rus: int = 5
    start_fy: int = 2024
    num_fys: int = 4
    seed: int = 42


# ---------------------------------------------------------------------------
# File management endpoints
# ---------------------------------------------------------------------------

@app.get("/api/file/info", tags=["file"])
async def file_info():
    """Return info about the currently loaded workbook."""
    s = get_store()
    if not s.current_file:
        return {
            "loaded": False,
            "file": None,
            "path": None,
            "last_modified": None,
            "ru_count": 0,
            "resource_count": 0,
        }
    mtime = None
    if s.file_path and os.path.exists(s.file_path):
        mtime = datetime.fromtimestamp(s.last_modified).isoformat()
    return {
        "loaded": True,
        "file": s.current_file,
        "path": s.file_path,
        "last_modified": mtime,
        "ru_count": len(s.ru_ids),
        "resource_count": len(s.resources),
        "month_range": {
            "start": s.month_cols[0] if s.month_cols else None,
            "end": s.month_cols[-1] if s.month_cols else None,
        },
    }


@app.post("/api/file/upload", tags=["file"])
async def upload_file(file: UploadFile = File(...)):
    """Upload a new workbook and reload."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)

    filename = file.filename or "uploaded_workbook.xlsx"
    dest = os.path.join(data_dir, filename)

    try:
        contents = await file.read()
        with open(dest, "wb") as f:
            f.write(contents)
        load_workbook(dest)
        s = get_store()
        return {
            "success": True,
            "file": filename,
            "path": dest,
            "ru_count": len(s.ru_ids),
            "resource_count": len(s.resources),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to load workbook: {e}")


@app.post("/api/file/reload", tags=["file"])
async def reload_file():
    """Force reload the current workbook from disk."""
    try:
        s = reload()
        return {
            "success": True,
            "file": s.current_file,
            "ru_count": len(s.ru_ids),
            "resource_count": len(s.resources),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/file/last-modified", tags=["file"])
async def last_modified_endpoint():
    """Return last modified timestamp of current workbook."""
    s = get_store()
    if not s.file_path or not os.path.exists(s.file_path):
        return {"last_modified": None, "file": None}
    mtime = os.path.getmtime(s.file_path)
    disk_mtime = datetime.fromtimestamp(mtime).isoformat()
    loaded_mtime = datetime.fromtimestamp(s.last_modified).isoformat() if s.last_modified else None
    needs_reload = (mtime > s.last_modified) if s.last_modified else True
    return {
        "last_modified": disk_mtime,
        "loaded_at": loaded_mtime,
        "file": s.current_file,
        "needs_reload": needs_reload,
    }


# ---------------------------------------------------------------------------
# Alerts & active resources
# ---------------------------------------------------------------------------

@app.get("/api/alerts", tags=["alerts"])
async def get_alerts():
    """Return active alerts based on health scores and resourcing issues."""
    try:
        s = get_store()
        from services.analytics import compute_health_score, add_months
        from services.insights_engine import generate_portfolio_insights

        alerts = []
        cm = CURRENT_MONTH

        # Health-based alerts
        for ru_id in s.ru_ids:
            h = compute_health_score(ru_id, s)
            if h["status"] == "red":
                name = s.ru_details[ru_id].name if ru_id in s.ru_details else ru_id
                alerts.append({
                    "id": f"health-{ru_id}",
                    "type": "health",
                    "severity": "critical",
                    "title": f"{name} health critical",
                    "description": f"Health score {h['score']}/100. Budget, burn rate, or forecast consistency issue.",
                    "ru_id": ru_id,
                    "timestamp": datetime.utcnow().isoformat(),
                })
            elif h["status"] == "amber":
                name = s.ru_details[ru_id].name if ru_id in s.ru_details else ru_id
                alerts.append({
                    "id": f"health-{ru_id}",
                    "type": "health",
                    "severity": "warning",
                    "title": f"{name} health amber",
                    "description": f"Health score {h['score']}/100. Monitoring recommended.",
                    "ru_id": ru_id,
                    "timestamp": datetime.utcnow().isoformat(),
                })

        # Rolling off within 60 days (~2 months)
        rolling_soon = [
            res for res in s.resources.values()
            if res.status == "Rolling Off"
            and res.end_date
            and cm <= res.end_date <= add_months(cm, 2)
        ]
        if rolling_soon:
            alerts.append({
                "id": "rolling-off-soon",
                "type": "resourcing",
                "severity": "warning",
                "title": f"{len(rolling_soon)} resources rolling off within 2 months",
                "description": ", ".join(r.name for r in rolling_soon[:5]),
                "ru_id": None,
                "timestamp": datetime.utcnow().isoformat(),
            })

        # Vacancies
        vacancies = [r for r in s.resources.values() if r.status in ("Vacancy", "TBD")]
        if vacancies:
            alerts.append({
                "id": "vacancies",
                "type": "resourcing",
                "severity": "info",
                "title": f"{len(vacancies)} open vacancies",
                "description": "Unfilled positions may impact delivery.",
                "ru_id": None,
                "timestamp": datetime.utcnow().isoformat(),
            })

        return sorted(alerts, key=lambda x: {"critical": 0, "warning": 1, "info": 2}.get(x["severity"], 3))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/active-resources", tags=["resources"])
async def active_resources_endpoint():
    """Return all currently active resources (not vacancy, not rolled off)."""
    try:
        s = get_store()
        cm = CURRENT_MONTH
        result = []
        for res in s.resources.values():
            if res.status in ("Vacancy", "TBD"):
                continue
            if res.end_date and res.end_date < cm:
                continue
            if res.start_date and res.start_date > cm:
                continue
            result.append({
                "enterprise_id": res.enterprise_id,
                "name": res.name,
                "role": res.role,
                "level": res.level,
                "country": res.country,
                "lcr": res.lcr,
                "status": res.status,
                "ru_id": res.ru_id,
                "start_date": res.start_date,
                "end_date": res.end_date,
            })
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/over-budget-rus", tags=["summary"])
async def over_budget_rus():
    """Return RUs where EAC > Budget."""
    try:
        s = get_store()
        from services.analytics import compute_eac
        result = []
        for ru_id in s.ru_ids:
            if ru_id not in s.ru_details:
                continue
            ru = s.ru_details[ru_id]
            eac = compute_eac(ru_id, s)
            if eac > ru.total_budget:
                overspend = eac - ru.total_budget
                pct = overspend / ru.total_budget * 100 if ru.total_budget else 0
                result.append({
                    "ru_id": ru_id,
                    "name": ru.name,
                    "budget": round(ru.total_budget, 2),
                    "eac": round(eac, 2),
                    "overspend": round(overspend, 2),
                    "overspend_pct": round(pct, 1),
                })
        return sorted(result, key=lambda x: -x["overspend_pct"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Projects / multi-workbook
# ---------------------------------------------------------------------------

@app.get("/api/projects", tags=["projects"])
async def list_projects():
    """List available workbooks in the data directory."""
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        data_dir = os.path.join(base_dir, "data")
        projects = []
        if os.path.exists(data_dir):
            for fname in os.listdir(data_dir):
                if fname.endswith((".xlsx", ".xlsm", ".xls")):
                    fpath = os.path.join(data_dir, fname)
                    mtime = os.path.getmtime(fpath)
                    s = get_store()
                    projects.append({
                        "file": fname,
                        "path": fpath,
                        "last_modified": datetime.fromtimestamp(mtime).isoformat(),
                        "is_active": fpath == s.file_path,
                        "size_kb": round(os.path.getsize(fpath) / 1024, 1),
                    })
        return {"projects": projects, "active": get_store().current_file}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/projects/switch", tags=["projects"])
async def switch_project(req: ProjectSwitchRequest):
    """Switch to a different workbook."""
    try:
        if not os.path.exists(req.file_path):
            # Check relative to data dir
            base_dir = os.path.dirname(os.path.abspath(__file__))
            alt = os.path.join(base_dir, "data", req.file_path)
            if os.path.exists(alt):
                req.file_path = alt
            else:
                raise HTTPException(status_code=404, detail=f"File not found: {req.file_path}")
        s = load_workbook(req.file_path)
        return {
            "success": True,
            "file": s.current_file,
            "ru_count": len(s.ru_ids),
            "resource_count": len(s.resources),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Sample data regeneration
# ---------------------------------------------------------------------------

@app.post("/api/sample/regenerate", tags=["sample"])
async def regenerate_sample(rus: int = Query(default=5, ge=1, le=20)):
    """Regenerate the sample workbook."""
    try:
        import importlib, seed_sample_data as _ssd
        importlib.reload(_ssd)
        from seed_sample_data import generate_workbook
        import random
        seed = random.randint(1, 9999)
        path = generate_workbook(rus=rus, start_fy=2024, num_fys=4, seed=seed)
        load_workbook(path)
        s = get_store()
        return {
            "success": True,
            "file": s.current_file,
            "path": path,
            "ru_count": len(s.ru_ids),
            "resource_count": len(s.resources),
            "seed_used": seed,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Health & root
# ---------------------------------------------------------------------------

@app.get("/", tags=["health"])
async def root():
    """Root health check."""
    s = get_store()
    return {
        "message": PROJECT_NAME,
        "status": "running",
        "port": 8042,
        "contract_label": CONTRACT_LABEL,
        "current_month": CURRENT_MONTH,
        "workbook_loaded": bool(s.current_file),
        "ru_count": len(s.ru_ids),
        "resource_count": len(s.resources),
    }


@app.get("/api/health", tags=["health"])
async def health_check():
    """Detailed health check."""
    s = get_store()
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "workbook": s.current_file or "none",
        "ru_count": len(s.ru_ids),
        "resource_count": len(s.resources),
    }


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

@app.on_event("startup")
async def startup():
    """Auto-load workbook on startup. Generate sample if missing."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    for rel_path in DEFAULT_FILE_PATHS:
        abs_path = os.path.join(base_dir, rel_path)
        if os.path.exists(abs_path):
            try:
                load_workbook(abs_path)
                print(f"[startup] Loaded: {abs_path}")
                return
            except Exception as e:
                print(f"[startup] Failed to load {abs_path}: {e}")

    # Generate sample workbook
    print("[startup] No workbook found. Generating sample data...")
    try:
        from seed_sample_data import generate_workbook
        path = generate_workbook()
        load_workbook(path)
        print(f"[startup] Generated and loaded: {path}")
    except Exception as e:
        print(f"[startup] WARNING: Could not generate sample data: {e}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8042,
        reload=True,
        reload_dirs=[os.path.dirname(os.path.abspath(__file__))],
    )
