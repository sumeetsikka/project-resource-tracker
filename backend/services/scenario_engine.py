"""
services/scenario_engine.py — Scenario calculation engine.
"""
from __future__ import annotations

from typing import List, Dict

from config import CURRENT_MONTH
from services.analytics import (
    compute_eac, get_all_months, add_months, is_subcontractor,
)


def calculate_scenario(ru_id: str, changes: List[dict], store) -> dict:
    """
    Calculate scenario impact for a given set of changes on an RU.

    change actions:
      add        — add a new resource (role, level, lcr, start_month, end_month)
      remove     — remove resource by enterprise_id (from start_month onwards)
      rate_change — change lcr for enterprise_id (from start_month onwards)

    Returns: {eac_before, eac_after, delta, monthly_impact: [{month, before, after, delta}]}
    """
    cm = CURRENT_MONTH
    all_months = get_all_months(store)

    # Build baseline monthly costs for this RU
    def ru_monthly_cost(month: str) -> float:
        total = 0.0
        if ru_id in store.ru_details:
            for ms in store.ru_details[ru_id].monthly_summary:
                if ms.month == month:
                    return ms.actuals if month < cm else ms.eac
        # Fallback: sum resource costs
        for res in store.resources.values():
            if res.ru_id != ru_id:
                continue
            if month < cm:
                total += res.monthly_cost.get(month, 0)
            else:
                total += res.monthly_cost.get(month, res.lcr * res.monthly_hours.get(month, 0))
        return total

    before_monthly = {m: ru_monthly_cost(m) for m in all_months}
    after_monthly = dict(before_monthly)

    for change in changes:
        action = change.get("action", "")
        start_m = change.get("start_month", cm)
        end_m = change.get("end_month", all_months[-1] if all_months else cm)

        if action == "add":
            lcr = float(change.get("lcr", 120))
            monthly_hours = float(change.get("months", 160))
            for month in all_months:
                if month < cm:
                    continue
                if start_m <= month <= end_m:
                    after_monthly[month] = after_monthly.get(month, 0) + lcr * monthly_hours

        elif action == "remove":
            eid = change.get("enterprise_id", "")
            res = store.resources.get(eid)
            if res and res.ru_id == ru_id:
                # Ensure not a subcontractor — never recommend SC for roll-off
                if is_subcontractor(res):
                    continue
                for month in all_months:
                    if month < cm:
                        continue
                    if month >= start_m:
                        cost = res.monthly_cost.get(month, res.lcr * res.monthly_hours.get(month, 160))
                        after_monthly[month] = max(0, after_monthly.get(month, 0) - cost)

        elif action == "rate_change":
            eid = change.get("enterprise_id", "")
            new_rate = float(change.get("lcr", 0))
            res = store.resources.get(eid)
            if res and res.ru_id == ru_id and new_rate > 0:
                for month in all_months:
                    if month < cm or month < start_m:
                        continue
                    hours = res.monthly_hours.get(month, 160)
                    old_cost = res.monthly_cost.get(month, res.lcr * hours)
                    new_cost = new_rate * hours
                    diff = new_cost - old_cost
                    after_monthly[month] = after_monthly.get(month, 0) + diff

    eac_before = sum(
        before_monthly[m] for m in all_months if m >= cm
    ) + sum(
        before_monthly[m] for m in all_months if m < cm
    )
    eac_after = sum(
        after_monthly[m] for m in all_months if m >= cm
    ) + sum(
        before_monthly[m] for m in all_months if m < cm
    )

    monthly_impact = []
    for m in all_months:
        if m < cm:
            continue
        monthly_impact.append({
            "month": m,
            "before": round(before_monthly[m], 2),
            "after": round(after_monthly[m], 2),
            "delta": round(after_monthly[m] - before_monthly[m], 2),
        })

    return {
        "ru_id": ru_id,
        "eac_before": round(eac_before, 2),
        "eac_after": round(eac_after, 2),
        "delta": round(eac_after - eac_before, 2),
        "monthly_impact": monthly_impact,
    }


def calculate_transfer_preview(from_ru: str, to_ru: str, amount: float, store) -> dict:
    """Preview a budget transfer between two RUs."""
    from services.analytics import compute_eac, compute_total_budget

    from_budget = (
        store.ru_details[from_ru].total_budget if from_ru in store.ru_details
        else sum(store.baseline.get(from_ru, {}).values())
    )
    to_budget = (
        store.ru_details[to_ru].total_budget if to_ru in store.ru_details
        else sum(store.baseline.get(to_ru, {}).values())
    )

    from_eac = compute_eac(from_ru, store)
    to_eac = compute_eac(to_ru, store)

    return {
        "from_ru_id": from_ru,
        "to_ru_id": to_ru,
        "transfer_amount": amount,
        "from_budget_before": round(from_budget, 2),
        "from_budget_after": round(from_budget - amount, 2),
        "from_variance_before": round(from_budget - from_eac, 2),
        "from_variance_after": round((from_budget - amount) - from_eac, 2),
        "to_budget_before": round(to_budget, 2),
        "to_budget_after": round(to_budget + amount, 2),
        "to_variance_before": round(to_budget - to_eac, 2),
        "to_variance_after": round((to_budget + amount) - to_eac, 2),
    }
