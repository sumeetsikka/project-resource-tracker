"""
services/insights_engine.py — Generate narrative insights from data (no LLM).
"""
from __future__ import annotations

from typing import List

from config import CURRENT_MONTH
from services.analytics import (
    compute_health_score, compute_eac, compute_spent_to_date,
    compute_total_budget, compute_total_eac, format_currency,
    is_subcontractor, get_fy, compute_mape, add_months, is_past_month,
)


def generate_portfolio_insights(store) -> List[dict]:
    insights = []
    cm = CURRENT_MONTH

    total_budget = compute_total_budget(store)
    total_eac = compute_total_eac(store)
    total_variance = total_budget - total_eac
    variance_pct = (total_variance / total_budget * 100) if total_budget else 0

    # Portfolio-level variance
    if variance_pct < -10:
        insights.append({
            "type": "budget",
            "severity": "critical",
            "title": "Portfolio Over Budget",
            "description": f"Portfolio is {abs(variance_pct):.1f}% over budget ({format_currency(abs(total_variance))} variance).",
            "ru_id": None,
        })
    elif variance_pct < -5:
        insights.append({
            "type": "budget",
            "severity": "warning",
            "title": "Portfolio Budget Pressure",
            "description": f"Portfolio is {abs(variance_pct):.1f}% over budget ({format_currency(abs(total_variance))} variance).",
            "ru_id": None,
        })
    elif variance_pct > 10:
        insights.append({
            "type": "budget",
            "severity": "info",
            "title": "Portfolio Under Budget",
            "description": f"Portfolio is {variance_pct:.1f}% under budget. Consider scope expansion or budget reallocation.",
            "ru_id": None,
        })

    # Per-RU health issues
    for ru_id in store.ru_ids:
        health = compute_health_score(ru_id, store)
        ru_name = store.ru_details[ru_id].name if ru_id in store.ru_details else ru_id
        if health["status"] == "red":
            insights.append({
                "type": "health",
                "severity": "critical",
                "title": f"{ru_name} Health Critical",
                "description": f"{ru_id} health score is {health['score']}/100 (red). Immediate attention required.",
                "ru_id": ru_id,
            })
        elif health["status"] == "amber":
            insights.append({
                "type": "health",
                "severity": "warning",
                "title": f"{ru_name} Health Amber",
                "description": f"{ru_id} health score is {health['score']}/100. Monitor closely.",
                "ru_id": ru_id,
            })

    # Rolling off resources
    rolling_off = [
        res for res in store.resources.values()
        if res.status == "Rolling Off"
        and res.end_date and cm <= res.end_date <= add_months(cm, 3)
    ]
    if rolling_off:
        insights.append({
            "type": "resourcing",
            "severity": "warning",
            "title": f"{len(rolling_off)} Resources Rolling Off Soon",
            "description": f"{len(rolling_off)} resources are rolling off within 3 months. Review backfill plans.",
            "ru_id": None,
        })

    # Vacancies
    vacancies = [
        res for res in store.resources.values()
        if res.status in ("Vacancy", "TBD")
    ]
    if vacancies:
        insights.append({
            "type": "resourcing",
            "severity": "info",
            "title": f"{len(vacancies)} Open Vacancies",
            "description": f"There are {len(vacancies)} unfilled positions. Fill to prevent delivery risk.",
            "ru_id": None,
        })

    return insights


def generate_ru_insights(ru_id: str, store) -> List[dict]:
    insights = []
    cm = CURRENT_MONTH

    if ru_id not in store.ru_details:
        return [{"type": "info", "severity": "info", "title": "No data", "description": "No data for this RU.", "ru_id": ru_id}]

    ru = store.ru_details[ru_id]
    health = compute_health_score(ru_id, store)
    budget = ru.total_budget
    eac = compute_eac(ru_id, store)
    variance = budget - eac
    variance_pct = (variance / budget * 100) if budget else 0

    insights.append({
        "type": "health",
        "severity": health["status"],
        "title": f"Health Score: {health['score']}/100",
        "description": (
            f"Variance component: {health['variance_component']}, "
            f"Burn rate: {health['burn_rate_component']}, "
            f"Consistency: {health['consistency_component']}."
        ),
        "ru_id": ru_id,
    })

    if variance_pct < -5:
        insights.append({
            "type": "budget",
            "severity": "critical" if variance_pct < -10 else "warning",
            "title": "Over Budget",
            "description": f"{ru_id} is {abs(variance_pct):.1f}% over budget. EAC: {format_currency(eac)}, Budget: {format_currency(budget)}.",
            "ru_id": ru_id,
        })

    # Resources rolling off
    rolling = [
        res for res in store.resources.values()
        if res.ru_id == ru_id
        and res.status == "Rolling Off"
        and res.end_date and res.end_date >= cm
    ]
    if rolling:
        insights.append({
            "type": "resourcing",
            "severity": "warning",
            "title": f"{len(rolling)} Resources Rolling Off",
            "description": f"{', '.join(r.name for r in rolling[:3])}{'...' if len(rolling) > 3 else ''} rolling off.",
            "ru_id": ru_id,
        })

    # Monthly trend anomalies
    if ru.monthly_summary:
        past = [ms for ms in ru.monthly_summary if ms.month < cm]
        if len(past) >= 3:
            recent = past[-3:]
            variances = [ms.variance for ms in recent]
            if all(v < 0 for v in variances):
                insights.append({
                    "type": "trend",
                    "severity": "warning",
                    "title": "Consistent Over-spend Trend",
                    "description": f"Last 3 months have been over baseline. Total overspend: {format_currency(abs(sum(variances)))}.",
                    "ru_id": ru_id,
                })

    return insights


def detect_anomalies(store) -> List[dict]:
    anomalies = []
    cm = CURRENT_MONTH

    for ru_id in store.ru_ids:
        if ru_id not in store.ru_details:
            continue
        ru = store.ru_details[ru_id]
        past = [ms for ms in ru.monthly_summary if ms.month < cm and ms.baseline > 0]
        for ms in past:
            if ms.baseline > 0:
                pct = abs(ms.actuals - ms.baseline) / ms.baseline * 100
                if pct > 30:
                    anomalies.append({
                        "ru_id": ru_id,
                        "month": ms.month,
                        "type": "spend_spike",
                        "description": f"{ru_id} month {ms.month}: {pct:.0f}% deviation from baseline.",
                        "value": ms.actuals,
                        "baseline": ms.baseline,
                    })

    # Resources with zero hours in recent months
    for res in store.resources.values():
        if res.status == "Active" and res.end_date and res.end_date >= cm:
            recent_months = [add_months(cm, -i) for i in range(1, 3)]
            zero_months = [m for m in recent_months if res.monthly_hours.get(m, 0) == 0]
            if len(zero_months) >= 2:
                anomalies.append({
                    "ru_id": res.ru_id,
                    "enterprise_id": res.enterprise_id,
                    "type": "zero_hours",
                    "description": f"{res.name} ({res.enterprise_id}) has no hours in recent months despite Active status.",
                })

    return anomalies[:50]  # limit


def check_data_quality(store) -> List[dict]:
    issues = []

    # Resources without RU assignment
    no_ru = [res for res in store.resources.values() if not res.ru_id]
    if no_ru:
        issues.append({
            "type": "missing_data",
            "severity": "warning",
            "description": f"{len(no_ru)} resources have no RU assignment.",
            "count": len(no_ru),
        })

    # Resources with no LCR
    no_lcr = [res for res in store.resources.values() if not res.lcr]
    if no_lcr:
        issues.append({
            "type": "missing_data",
            "severity": "warning",
            "description": f"{len(no_lcr)} resources have no LCR (rate).",
            "count": len(no_lcr),
        })

    # RUs with no monthly summary
    for ru_id in store.ru_ids:
        if ru_id not in store.ru_details:
            issues.append({
                "type": "missing_data",
                "severity": "critical",
                "description": f"{ru_id} has no detail sheet data.",
                "ru_id": ru_id,
            })
        elif not store.ru_details[ru_id].monthly_summary:
            issues.append({
                "type": "missing_data",
                "severity": "warning",
                "description": f"{ru_id} has no monthly summary data.",
                "ru_id": ru_id,
            })

    # Baseline missing
    for ru_id in store.ru_ids:
        if ru_id not in store.baseline or not store.baseline[ru_id]:
            issues.append({
                "type": "missing_data",
                "severity": "warning",
                "description": f"{ru_id} has no baseline data.",
                "ru_id": ru_id,
            })

    return issues


def generate_narrative(store) -> str:
    """Generate a textual executive summary from the data."""
    cm = CURRENT_MONTH
    total_budget = compute_total_budget(store)
    total_eac = compute_total_eac(store)
    variance = total_budget - total_eac
    variance_pct = (variance / total_budget * 100) if total_budget else 0

    red_rus = []
    amber_rus = []
    green_rus = []
    for ru_id in store.ru_ids:
        h = compute_health_score(ru_id, store)
        name = store.ru_details[ru_id].name if ru_id in store.ru_details else ru_id
        if h["status"] == "red":
            red_rus.append(name)
        elif h["status"] == "amber":
            amber_rus.append(name)
        else:
            green_rus.append(name)

    headcount = sum(
        1 for res in store.resources.values()
        if res.status not in ("Vacancy", "TBD")
        and (not res.end_date or res.end_date >= cm)
    )
    vacancies = sum(1 for res in store.resources.values() if res.status in ("Vacancy", "TBD"))
    rolling_off_count = sum(
        1 for res in store.resources.values()
        if res.status == "Rolling Off"
        and res.end_date and res.end_date >= cm
        and res.end_date <= add_months(cm, 3)
    )

    status_word = "over budget" if variance < 0 else "under budget"
    direction = "pressure" if variance < 0 else "headroom"

    lines = [
        f"Portfolio Executive Summary — {cm}",
        "",
        f"The portfolio consists of {len(store.ru_ids)} RUs with a total budget of "
        f"{format_currency(total_budget)}. The current EAC is {format_currency(total_eac)}, "
        f"resulting in a {abs(variance_pct):.1f}% variance ({status_word}, {format_currency(abs(variance))}).",
        "",
    ]

    if red_rus:
        lines.append(f"CRITICAL: {', '.join(red_rus)} {'is' if len(red_rus) == 1 else 'are'} in red health status and require immediate attention.")
    if amber_rus:
        lines.append(f"WATCH: {', '.join(amber_rus)} {'is' if len(amber_rus) == 1 else 'are'} in amber status — close monitoring recommended.")
    if green_rus:
        lines.append(f"ON TRACK: {', '.join(green_rus)} {'is' if len(green_rus) == 1 else 'are'} performing well (green status).")

    lines.append("")
    lines.append(
        f"Resourcing: {headcount} active resources across {len(store.ru_ids)} RUs. "
        f"{vacancies} vacancies require filling. "
        f"{rolling_off_count} resources are scheduled to roll off in the next 3 months."
    )

    if store.changes:
        lines.append(f"\n{len(store.changes)} approved changes are on record, representing scope or cost adjustments to the programme.")

    return "\n".join(lines)
