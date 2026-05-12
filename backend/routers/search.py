"""
routers/search.py — Search endpoint.
Mounted at /api/search in main.py (router includes prefix).
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from data_loader import get_store

router = APIRouter()


@router.get("/")
async def search(q: str = Query(..., description="Search query")):
    """
    Full-text search across RUs, resources, and changes.
    Returns [{type, id, name, description, match_field}]
    """
    try:
        if not q or len(q.strip()) < 2:
            return []

        store = get_store()
        query = q.strip().lower()
        results = []

        # Search RUs
        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            match_field = None
            if query in ru_id.lower():
                match_field = "ru_id"
            elif query in ru.name.lower():
                match_field = "name"
            elif query in (ru.phase or "").lower():
                match_field = "phase"
            elif query in (ru.pm or "").lower():
                match_field = "pm"

            if match_field:
                results.append({
                    "type": "ru",
                    "id": ru_id,
                    "name": ru.name,
                    "description": f"Phase: {ru.phase} | PM: {ru.pm}",
                    "match_field": match_field,
                })

        # Search resources
        for eid, res in store.resources.items():
            match_field = None
            if query in eid.lower():
                match_field = "enterprise_id"
            elif query in res.name.lower():
                match_field = "name"
            elif query in (res.role or "").lower():
                match_field = "role"
            elif query in (res.level or "").lower():
                match_field = "level"
            elif query in (res.country or "").lower():
                match_field = "country"

            if match_field:
                results.append({
                    "type": "resource",
                    "id": eid,
                    "name": res.name,
                    "description": f"Role: {res.role} | Level: {res.level} | RU: {res.ru_id}",
                    "match_field": match_field,
                })

        # Search changes
        for change in store.changes:
            match_field = None
            desc = (change.get("description") or "").lower()
            cid = (change.get("id") or "").lower()
            if query in cid:
                match_field = "id"
            elif query in desc:
                match_field = "description"
            elif query in (change.get("ru_id") or "").lower():
                match_field = "ru_id"

            if match_field:
                results.append({
                    "type": "change",
                    "id": change.get("id", ""),
                    "name": change.get("id", ""),
                    "description": change.get("description", ""),
                    "match_field": match_field,
                    "ru_id": change.get("ru_id", ""),
                })

        # Limit results
        return results[:100]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
