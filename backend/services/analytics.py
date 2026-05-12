"""
services/analytics.py — Core analytics functions used across all routers.
"""
from __future__ import annotations

import math
from typing import List, Optional

from config import CURRENT_MONTH, FY_START_MONTH


# ---------------------------------------------------------------------------
# Type alias (avoid circular import)
# ---------------------------------------------------------------------------
# DataStore and Resource imported lazily inside functions where needed.


# ---------------------------------------------------------------------------
# FY helpers
# ---------------------------------------------------------------------------

def get_fy(month: str) -> str:
    """Return FY label for a month string YYYY-MM. Accenture Sep FY."""
    y, m = int(month[:4]), int(month[5:7])
    return f"FY{y + 1}" if m >= FY_START_MONTH else f"FY{y}"


def get_fy_year(month: str) -> int:
    return int(get_fy(month)[2:])


def fy_start_month(fy_year: int) -> str:
    return f"{fy_year - 1:04d}-{FY_START_MONTH:02d}"


def fy_end_month(fy_year: int) -> str:
    """Last month of FY (August of fy_year)."""
    return f"{fy_year:04d}-08"


def get_month_range(start_fy: int, num_fys: int = 4) -> List[str]:
    """Return all months for num_fys starting from start_fy."""
    months = []
    y = start_fy - 1
    m = FY_START_MONTH
    for _ in range(num_fys * 12):
        months.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


def months_between(m1: str, m2: str) -> int:
    """Number of months from m1 to m2 (can be negative)."""
    y1, mo1 = int(m1[:4]), int(m1[5:7])
    y2, mo2 = int(m2[:4]), int(m2[5:7])
    return (y2 - y1) * 12 + (mo2 - mo1)


def add_months(month: str, n: int) -> str:
    y, m = int(month[:4]), int(month[5:7])
    m += n
    while m > 12:
        m -= 12
        y += 1
    while m < 1:
        m += 12
        y -= 1
    return f"{y:04d}-{m:02d}"


def is_past_month(month: str, current_month: str = None) -> bool:
    cm = current_month or CURRENT_MONTH
    return month < cm


def is_current_or_future(month: str, current_month: str = None) -> bool:
    cm = current_month or CURRENT_MONTH
    return month >= cm


def format_currency(amount: float) -> str:
    if abs(amount) >= 1_000_000:
        return f"${amount / 1_000_000:.2f}M"
    if abs(amount) >= 1_000:
        return f"${amount / 1_000:.1f}K"
    return f"${amount:.0f}"


def get_all_months(store) -> List[str]:
    """Return sorted list of all month columns."""
    return sorted(store.month_cols) if store.month_cols else []


# ---------------------------------------------------------------------------
# Resource helpers
# ---------------------------------------------------------------------------

def is_subcontractor(resource) -> bool:
    """Return True if resource is a subcontractor."""
    status = (resource.status or "").lower()
    role = (resource.role or "").lower()
    return "sc" in status or "(sc)" in role or "subcontract" in role


# ---------------------------------------------------------------------------
# Compute functions
# ---------------------------------------------------------------------------

def compute_spent_to_date(ru_id: str, store, through_month: str = None) -> float:
    """Sum of actuals (monthly_cost) for a RU up to (not including) through_month."""
    cm = through_month or CURRENT_MONTH

    # Try monthly_summary first
    if ru_id in store.ru_details:
        ru = store.ru_details[ru_id]
        total = sum(ms.actuals for ms in ru.monthly_summary if ms.month < cm)
        if total > 0:
            return total

    # Fallback: sum resource costs
    total = 0.0
    for res in store.resources.values():
        if res.ru_id != ru_id:
            continue
        for month, cost in res.monthly_cost.items():
            if month < cm:
                total += cost
    return total


def compute_eac(ru_id: str, store) -> float:
    """Compute EAC = actuals to date + remaining forecast."""
    cm = CURRENT_MONTH
    if ru_id in store.ru_details:
        ru = store.ru_details[ru_id]
        actuals = sum(ms.actuals for ms in ru.monthly_summary if ms.month < cm)
        forecast = sum(ms.eac for ms in ru.monthly_summary if ms.month >= cm)
        if actuals + forecast > 0:
            return actuals + forecast

    # Fallback: use baseline for future
    spent = compute_spent_to_date(ru_id, store)
    future_baseline = sum(
        v for m, v in store.baseline.get(ru_id, {}).items() if m >= cm
    )
    return spent + future_baseline


def compute_mape(actuals: List[float], forecasts: List[float]) -> float:
    """Mean Absolute Percentage Error."""
    if not actuals or not forecasts:
        return 0.0
    pairs = [(a, f) for a, f in zip(actuals, forecasts) if a != 0]
    if not pairs:
        return 0.0
    return sum(abs(a - f) / abs(a) * 100 for a, f in pairs) / len(pairs)


def compute_health_score(ru_id: str, store) -> dict:
    """
    Compute health score 0-100 for a RU.
    Returns {score, status, variance_component, burn_rate_component, consistency_component}
    """
    cm = CURRENT_MONTH

    # Get budget
    budget = 0.0
    if ru_id in store.ru_details:
        budget = store.ru_details[ru_id].total_budget
    if budget == 0:
        budget = sum(store.baseline.get(ru_id, {}).values())

    # EAC and variance
    eac = compute_eac(ru_id, store)
    variance = budget - eac

    # Variance component
    if budget > 10000:
        variance_component = max(0, 100 - min(100, abs(variance / budget) * 200))
    else:
        variance_component = 50.0

    # Burn rate component
    all_months = sorted(store.month_cols) if store.month_cols else []
    total_months = len(all_months)
    elapsed_months = len([m for m in all_months if m < cm])

    if total_months > 0 and elapsed_months > 0 and budget > 0:
        spent = compute_spent_to_date(ru_id, store)
        expected_spend = budget * (elapsed_months / total_months)
        burn_rate = spent / expected_spend if expected_spend > 0 else 1.0
        burn_rate = max(0.0, min(2.0, burn_rate))
        burn_rate_component = max(0, 100 - abs(burn_rate - 1) * 100)
    else:
        burn_rate_component = 50.0

    # Consistency component (MAPE between baseline and actuals)
    if ru_id in store.ru_details:
        ru = store.ru_details[ru_id]
        past_months = [ms for ms in ru.monthly_summary if ms.month < cm and ms.baseline > 0]
        if past_months:
            actuals_list = [ms.actuals for ms in past_months]
            baseline_list = [ms.baseline for ms in past_months]
            mape = compute_mape(baseline_list, actuals_list)
        else:
            mape = 15.0
    else:
        mape = 15.0

    if mape < 15:
        consistency_component = 80.0
    elif mape < 30:
        consistency_component = 60.0
    else:
        consistency_component = 40.0

    score = (
        0.4 * variance_component +
        0.3 * burn_rate_component +
        0.3 * consistency_component
    )
    score = round(max(0, min(100, score)), 1)

    if score >= 75:
        status = "green"
    elif score >= 50:
        status = "amber"
    else:
        status = "red"

    return {
        "score": score,
        "status": status,
        "variance_component": round(variance_component, 1),
        "burn_rate_component": round(burn_rate_component, 1),
        "consistency_component": round(consistency_component, 1),
    }


def compute_portfolio_health(store) -> dict:
    """Aggregate health across all RUs."""
    scores = []
    for ru_id in store.ru_ids:
        h = compute_health_score(ru_id, store)
        scores.append(h["score"])
    if not scores:
        return {"score": 0, "status": "red"}
    avg = sum(scores) / len(scores)
    status = "green" if avg >= 75 else ("amber" if avg >= 50 else "red")
    return {"score": round(avg, 1), "status": status}


def compute_total_budget(store) -> float:
    total = 0.0
    for ru_id in store.ru_ids:
        if ru_id in store.ru_details:
            total += store.ru_details[ru_id].total_budget
        else:
            total += sum(store.baseline.get(ru_id, {}).values())
    return total


def compute_total_eac(store) -> float:
    return sum(compute_eac(ru_id, store) for ru_id in store.ru_ids)


def compute_headcount(store) -> int:
    cm = CURRENT_MONTH
    return sum(
        1 for res in store.resources.values()
        if res.status not in ("Vacancy", "TBD")
        and (not res.end_date or res.end_date >= cm)
        and (not res.start_date or res.start_date <= cm)
    )
