"""
routers/org.py — Org chart endpoint.
Mounted at /api/org in main.py.
"""
from fastapi import APIRouter, HTTPException

from config import ORG_PEERS, SECONDED_TEAM

router = APIRouter()


@router.get("/chart")
async def org_chart():
    """Return org chart structure from config."""
    try:
        return {
            "peers": ORG_PEERS,
            "seconded": SECONDED_TEAM,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
