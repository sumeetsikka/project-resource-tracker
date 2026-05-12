"""
routers/resources.py — Resource endpoints.
Mounted at /api/resources in main.py.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from config import CURRENT_MONTH
from data_loader import get_store
from services.analytics import (
    get_all_months, add_months, is_subcontractor, is_past_month,
)

router = APIRouter()


def _res_to_dict(res, ru_id_override: Optional[str] = None) -> dict:
    return {
        "enterprise_id": res.enterprise_id,
        "name": res.name,
        "role": res.role,
        "level": res.level,
        "country": res.country,
        "lcr": res.lcr,
        "status": res.status,
        "start_date": res.start_date,
        "end_date": res.end_date,
        "ru_id": ru_id_override or res.ru_id,
        "ru_ids": list(res.ru_ids) if getattr(res, "ru_ids", None) else ([res.ru_id] if res.ru_id else []),
        "is_subcontractor": is_subcontractor(res),
        "monthly_hours_sum": round(sum(res.monthly_hours.values()), 1),
        "monthly_cost_sum": round(sum(res.monthly_cost.values()), 2),
    }


def _expand_assignments(resources):
    """Expand each resource into one row per RU assignment when it has multiple."""
    out = []
    for r in resources:
        rids = list(getattr(r, "ru_ids", None) or [])
        if not rids and r.ru_id:
            rids = [r.ru_id]
        if not rids:
            out.append(_res_to_dict(r))
        else:
            for rid in rids:
                out.append(_res_to_dict(r, ru_id_override=rid))
    return out


@router.get("/all")
async def all_resources(
    ru_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    level: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    """All resources with optional filters. Cross-RU resources expand into one row per assignment."""
    try:
        store = get_store()
        resources = list(store.resources.values())

        if status:
            resources = [r for r in resources if r.status.lower() == status.lower()]
        if level:
            resources = [r for r in resources if level.lower() in r.level.lower()]
        if country:
            resources = [r for r in resources if r.country.upper() == country.upper()]
        if search:
            s = search.lower()
            resources = [
                r for r in resources
                if s in r.name.lower() or s in r.enterprise_id.lower()
                or s in r.role.lower()
            ]

        rows = _expand_assignments(resources)
        if ru_id:
            rows = [r for r in rows if r["ru_id"] == ru_id]
        return rows
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/by-level")
async def by_level():
    """Resources grouped by level."""
    try:
        store = get_store()
        level_map: dict = {}

        for res in store.resources.values():
            lvl = res.level or "Unknown"
            if lvl not in level_map:
                level_map[lvl] = {"level": lvl, "count": 0, "total_cost": 0.0}
            level_map[lvl]["count"] += 1
            level_map[lvl]["total_cost"] += sum(res.monthly_cost.values())

        total = sum(d["count"] for d in level_map.values())
        result = []
        for d in sorted(level_map.values(), key=lambda x: x["level"]):
            d["total_cost"] = round(d["total_cost"], 2)
            d["pct"] = round(d["count"] / total * 100, 1) if total else 0
            result.append(d)

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/by-location")
async def by_location():
    """Resources grouped by country."""
    try:
        store = get_store()
        country_map: dict = {}

        for res in store.resources.values():
            c = res.country or "Unknown"
            if c not in country_map:
                country_map[c] = {"country": c, "count": 0, "total_cost": 0.0}
            country_map[c]["count"] += 1
            country_map[c]["total_cost"] += sum(res.monthly_cost.values())

        total = sum(d["count"] for d in country_map.values())
        result = []
        for d in sorted(country_map.values(), key=lambda x: -x["count"]):
            d["total_cost"] = round(d["total_cost"], 2)
            d["pct"] = round(d["count"] / total * 100, 1) if total else 0
            result.append(d)

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/headcount-trend")
async def headcount_trend():
    """Active headcount per month."""
    try:
        store = get_store()
        all_months = get_all_months(store)
        result = []

        for month in all_months:
            count = sum(
                1 for res in store.resources.values()
                if res.status not in ("Vacancy", "TBD")
                and (not res.start_date or res.start_date <= month)
                and (not res.end_date or res.end_date >= month)
            )
            result.append({"month": month, "headcount": count})

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ode-vs-actual-headcount")
async def ode_vs_actual():
    """ODE (baseline) plan vs actual headcount per month."""
    try:
        store = get_store()
        all_months = get_all_months(store)
        cm = CURRENT_MONTH
        result = []

        for month in all_months:
            planned = sum(
                1 for res in store.resources.values()
                if (not res.start_date or res.start_date <= month)
                and (not res.end_date or res.end_date >= month)
            )
            actual = sum(
                1 for res in store.resources.values()
                if res.status not in ("Vacancy", "TBD")
                and (not res.start_date or res.start_date <= month)
                and (not res.end_date or res.end_date >= month)
                and month <= cm
            )
            result.append({
                "month": month,
                "planned": planned,
                "actual": actual if month <= cm else None,
            })

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ode-vs-actual-by-ru")
async def ode_vs_actual_by_ru():
    """ODE vs actual headcount per RU per month."""
    try:
        store = get_store()
        all_months = get_all_months(store)
        cm = CURRENT_MONTH
        result = []

        for ru_id in store.ru_ids:
            ru_resources = [r for r in store.resources.values() if r.ru_id == ru_id]
            monthly = []
            for month in all_months:
                planned = sum(
                    1 for res in ru_resources
                    if (not res.start_date or res.start_date <= month)
                    and (not res.end_date or res.end_date >= month)
                )
                actual = sum(
                    1 for res in ru_resources
                    if res.status not in ("Vacancy", "TBD")
                    and (not res.start_date or res.start_date <= month)
                    and (not res.end_date or res.end_date >= month)
                ) if month <= cm else None
                monthly.append({"month": month, "planned": planned, "actual": actual})

            name = store.ru_details[ru_id].name if ru_id in store.ru_details else ru_id
            result.append({"ru_id": ru_id, "name": name, "monthly": monthly})

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/vacancies")
async def vacancies():
    """Resources with Vacancy or TBD status."""
    try:
        store = get_store()
        cm = CURRENT_MONTH
        result = []

        for res in store.resources.values():
            if res.status in ("Vacancy", "TBD"):
                result.append(_res_to_dict(res))

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/role-gap")
async def role_gap():
    """Level gaps: filled vs planned."""
    try:
        store = get_store()
        cm = CURRENT_MONTH
        level_analysis: dict = {}

        for res in store.resources.values():
            lvl = res.level or "Unknown"
            if lvl not in level_analysis:
                level_analysis[lvl] = {
                    "level": lvl,
                    "total": 0,
                    "filled": 0,
                    "vacant": 0,
                    "rolling_off": 0,
                }
            level_analysis[lvl]["total"] += 1
            if res.status == "Vacancy":
                level_analysis[lvl]["vacant"] += 1
            elif res.status == "Rolling Off" and res.end_date and res.end_date >= cm:
                level_analysis[lvl]["rolling_off"] += 1
                level_analysis[lvl]["filled"] += 1
            else:
                level_analysis[lvl]["filled"] += 1

        return sorted(level_analysis.values(), key=lambda x: x["level"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/role-gap/resources")
async def role_gap_resources(level: Optional[str] = Query(None)):
    """Resources for a specific level gap."""
    try:
        store = get_store()
        result = []
        for res in store.resources.values():
            if level and res.level != level:
                continue
            result.append(_res_to_dict(res))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/roll-schedule")
async def roll_schedule():
    """Resources rolling off in the next 12 months, grouped by month."""
    try:
        store = get_store()
        cm = CURRENT_MONTH
        end_limit = add_months(cm, 12)

        grouped: dict = {}
        for res in store.resources.values():
            if res.status == "Rolling Off" and res.end_date:
                if cm <= res.end_date <= end_limit:
                    m = res.end_date[:7]
                    grouped.setdefault(m, []).append({
                        "enterprise_id": res.enterprise_id,
                        "name": res.name,
                        "role": res.role,
                        "level": res.level,
                        "ru_id": res.ru_id,
                        "end_date": res.end_date,
                        "lcr": res.lcr,
                        "is_subcontractor": is_subcontractor(res),
                    })

        result = [
            {"month": month, "count": len(resources), "resources": resources}
            for month, resources in sorted(grouped.items())
        ]
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/timeline")
async def timeline():
    """All resources with timeline info."""
    try:
        store = get_store()
        result = []
        for res in store.resources.values():
            result.append({
                "enterprise_id": res.enterprise_id,
                "name": res.name,
                "role": res.role,
                "level": res.level,
                "ru_id": res.ru_id,
                "start_date": res.start_date,
                "end_date": res.end_date,
                "lcr": res.lcr,
                "status": res.status,
            })
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/timeline-gantt")
async def timeline_gantt():
    """Gantt-style timeline: list of {id, name, start, end, level, ru_id}."""
    try:
        store = get_store()
        result = []
        for res in store.resources.values():
            if not res.start_date:
                continue
            result.append({
                "id": res.enterprise_id,
                "name": res.name,
                "role": res.role,
                "level": res.level,
                "ru_id": res.ru_id,
                "start": res.start_date,
                "end": res.end_date or "",
                "status": res.status,
                "lcr": res.lcr,
                "is_subcontractor": is_subcontractor(res),
            })
        # Sort by start date
        result.sort(key=lambda x: x["start"])
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cost-compare")
async def cost_compare():
    """Compare costs by level, country, RU."""
    try:
        store = get_store()
        cm = CURRENT_MONTH

        by_level: dict = {}
        by_country: dict = {}
        by_ru: dict = {}

        for res in store.resources.values():
            total_cost = sum(res.monthly_cost.values())
            lvl = res.level or "Unknown"
            country = res.country or "Unknown"
            ru = res.ru_id or "Unknown"

            by_level[lvl] = by_level.get(lvl, 0) + total_cost
            by_country[country] = by_country.get(country, 0) + total_cost
            by_ru[ru] = by_ru.get(ru, 0) + total_cost

        return {
            "by_level": [{"level": k, "total_cost": round(v, 2)} for k, v in sorted(by_level.items())],
            "by_country": [{"country": k, "total_cost": round(v, 2)} for k, v in sorted(by_country.items(), key=lambda x: -x[1])],
            "by_ru": [{"ru_id": k, "total_cost": round(v, 2)} for k, v in sorted(by_ru.items())],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/rate-card-analysis")
async def rate_card_analysis():
    """Actual vs roster LCR per resource (future hours only)."""
    try:
        store = get_store()
        cm = CURRENT_MONTH
        result = []

        for res in store.resources.values():
            future_hours = sum(v for m, v in res.monthly_hours.items() if m >= cm)
            future_cost = sum(v for m, v in res.monthly_cost.items() if m >= cm)
            if future_hours == 0:
                continue
            effective_rate = future_cost / future_hours if future_hours else 0
            result.append({
                "enterprise_id": res.enterprise_id,
                "name": res.name,
                "role": res.role,
                "level": res.level,
                "ru_id": res.ru_id,
                "roster_lcr": res.lcr,
                "effective_rate": round(effective_rate, 2),
                "variance": round(effective_rate - res.lcr, 2),
                "future_hours": round(future_hours, 1),
                "future_cost": round(future_cost, 2),
            })

        return sorted(result, key=lambda x: abs(x["variance"]), reverse=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/matrix")
async def resource_matrix():
    """RU x Level matrix: count and cost per cell."""
    try:
        store = get_store()
        levels = sorted(set(r.level for r in store.resources.values() if r.level))
        rows = []

        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            level_data = {}
            for lvl in levels:
                matching = [
                    r for r in store.resources.values()
                    if r.ru_id == ru_id and r.level == lvl
                ]
                cost = sum(sum(r.monthly_cost.values()) for r in matching)
                level_data[lvl] = {
                    "count": len(matching),
                    "cost": round(cost, 2),
                }
            rows.append({
                "ru_id": ru_id,
                "name": ru.name,
                "levels": level_data,
                "total": sum(v["count"] for v in level_data.values()),
            })

        return {"levels": levels, "rows": rows}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/matrix/cell")
async def matrix_cell(
    ru_id: Optional[str] = Query(None),
    level: Optional[str] = Query(None),
):
    """Resources for a specific RU x Level cell."""
    try:
        store = get_store()
        result = []
        for res in store.resources.values():
            if ru_id and res.ru_id != ru_id:
                continue
            if level and res.level != level:
                continue
            result.append(_res_to_dict(res))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/optimize-allocation")
async def optimize_allocation():
    """
    Allocation optimisation recommendations.
    IMPORTANT: Never recommends subcontractors for roll-off.
    """
    try:
        store = get_store()
        cm = CURRENT_MONTH
        recommendations = []

        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            from services.analytics import compute_eac
            budget = ru.total_budget
            eac = compute_eac(ru_id, store)
            overspend = eac - budget

            if overspend <= 0:
                continue

            # Find non-SC resources with future hours that could be optimised
            ru_resources = [
                r for r in store.resources.values()
                if r.ru_id == ru_id
                and not is_subcontractor(r)  # NEVER recommend SC rolloffs
                and r.status == "Active"
                and r.end_date and r.end_date >= cm
            ]

            for res in sorted(ru_resources, key=lambda r: r.lcr, reverse=True)[:3]:
                future_cost = sum(v for m, v in res.monthly_cost.items() if m >= cm)
                if future_cost > 0:
                    recommendations.append({
                        "ru_id": ru_id,
                        "enterprise_id": res.enterprise_id,
                        "name": res.name,
                        "action": "Review allocation",
                        "reason": f"High-rate resource ({res.lcr:.0f}/hr) contributing to overspend in {ru_id}",
                        "potential_saving": round(future_cost * 0.1, 2),
                        "level": res.level,
                        "lcr": res.lcr,
                        "is_subcontractor": False,
                    })

        return recommendations
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/estimate")
async def cost_estimate(
    role: Optional[str] = Query(None),
    level: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
    months: int = Query(default=12),
):
    """Cost estimate for a role/level/country combination."""
    try:
        store = get_store()

        # Find matching resources to get average LCR
        matching = [
            r for r in store.resources.values()
            if (not level or level.lower() in r.level.lower())
            and (not country or r.country.upper() == country.upper())
        ]

        if matching:
            avg_lcr = sum(r.lcr for r in matching) / len(matching)
        else:
            # Fallback rates
            lvl_rates = {
                "manager": 180, "consultant": 140, "analyst": 100,
                "associate": 75, "specialist": 120,
            }
            avg_lcr = 120.0
            if level:
                for key, rate in lvl_rates.items():
                    if key in level.lower():
                        avg_lcr = rate
                        break

        monthly_hours = 168  # nominal
        monthly_cost = avg_lcr * monthly_hours
        total_cost = monthly_cost * months

        return {
            "role": role or "Generic",
            "level": level or "Any",
            "country": country or "Any",
            "months": months,
            "avg_lcr": round(avg_lcr, 2),
            "monthly_hours": monthly_hours,
            "monthly_cost": round(monthly_cost, 2),
            "total_cost": round(total_cost, 2),
            "based_on_sample_size": len(matching),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
