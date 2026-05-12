"""
services/forecasting.py — Forecast computations.
"""
from __future__ import annotations

from typing import List, Dict

from config import CURRENT_MONTH
from services.analytics import (
    compute_eac, compute_spent_to_date, compute_mape,
    get_all_months, is_past_month, add_months, get_fy,
)


def get_forecast_for_ru(ru_id: str, store) -> dict:
    """Return forecast data for one RU: months, actuals, forecast, baseline, eac."""
    cm = CURRENT_MONTH
    all_months = get_all_months(store)

    actuals = []
    forecast = []
    baseline = []

    if ru_id in store.ru_details:
        ru = store.ru_details[ru_id]
        summary_by_month = {ms.month: ms for ms in ru.monthly_summary}
        for month in all_months:
            ms = summary_by_month.get(month)
            b = store.baseline.get(ru_id, {}).get(month, 0)
            baseline.append(b)
            if month < cm:
                actuals.append(ms.actuals if ms else 0.0)
                forecast.append(0.0)
            else:
                actuals.append(0.0)
                forecast.append(ms.eac if ms else b)
    else:
        for month in all_months:
            b = store.baseline.get(ru_id, {}).get(month, 0)
            baseline.append(b)
            if month < cm:
                actuals.append(0.0)
                forecast.append(0.0)
            else:
                actuals.append(0.0)
                forecast.append(b)

    eac = compute_eac(ru_id, store)
    return {
        "ru_id": ru_id,
        "name": store.ru_details[ru_id].name if ru_id in store.ru_details else ru_id,
        "months": all_months,
        "actuals": actuals,
        "forecast": forecast,
        "baseline": baseline,
        "eac": eac,
    }


def compute_forecast_accuracy(store) -> List[dict]:
    """Compute MAPE per RU over past months."""
    cm = CURRENT_MONTH
    results = []

    for ru_id in store.ru_ids:
        if ru_id not in store.ru_details:
            continue
        ru = store.ru_details[ru_id]
        past = [ms for ms in ru.monthly_summary if ms.month < cm and ms.baseline > 0]
        if not past:
            results.append({
                "ru_id": ru_id,
                "name": ru.name,
                "mape": None,
                "mae": None,
                "months_compared": 0,
            })
            continue

        actual_list = [ms.actuals for ms in past]
        baseline_list = [ms.baseline for ms in past]
        mape = compute_mape(baseline_list, actual_list)
        mae = sum(abs(a - b) for a, b in zip(actual_list, baseline_list)) / len(past)

        results.append({
            "ru_id": ru_id,
            "name": ru.name,
            "mape": round(mape, 2),
            "mae": round(mae, 2),
            "months_compared": len(past),
        })

    return results


def compute_utilization(store) -> List[dict]:
    """Return utilization % per month (actual hours / available hours)."""
    cm = CURRENT_MONTH
    all_months = get_all_months(store)
    if not all_months:
        return []

    results = []
    for month in all_months:
        total_hours = 0.0
        available_hours = 0.0
        active_count = 0

        for res in store.resources.values():
            if res.status in ("Vacancy", "TBD"):
                continue
            if res.start_date and res.start_date > month:
                continue
            if res.end_date and res.end_date < month:
                continue
            active_count += 1
            available_hours += 168.0  # nominal monthly hours
            total_hours += res.monthly_hours.get(month, 0)

        util_pct = (total_hours / available_hours * 100) if available_hours > 0 else 0
        results.append({
            "month": month,
            "utilization_pct": round(util_pct, 1),
            "total_hours": round(total_hours, 0),
            "available_hours": round(available_hours, 0),
            "headcount": active_count,
        })

    return results


def project_eac_to_end(store) -> dict:
    """Project total EAC across all RUs to contract end."""
    all_months = get_all_months(store)
    cm = CURRENT_MONTH

    total_budget = 0.0
    total_eac = 0.0

    for ru_id in store.ru_ids:
        if ru_id in store.ru_details:
            total_budget += store.ru_details[ru_id].total_budget
        else:
            total_budget += sum(store.baseline.get(ru_id, {}).values())
        total_eac += compute_eac(ru_id, store)

    # Cumulative actuals + cumulative forecast by month
    cum_actuals = []
    cum_forecast = []
    running_actual = 0.0
    running_forecast = 0.0

    for month in all_months:
        month_actual = 0.0
        month_forecast = 0.0
        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            for ms in ru.monthly_summary:
                if ms.month == month:
                    if month < cm:
                        month_actual += ms.actuals
                    else:
                        month_forecast += ms.eac
                    break

        running_actual += month_actual
        running_forecast += month_forecast
        cum_actuals.append(round(running_actual, 2))
        cum_forecast.append(round(running_actual + running_forecast, 2))

    months_remaining = len([m for m in all_months if m >= cm])
    total_months = len(all_months)
    months_elapsed = total_months - months_remaining
    pct_elapsed = round(months_elapsed / total_months * 100, 1) if total_months > 0 else 0

    budget_line = [total_budget] * len(all_months)

    return {
        "months_remaining": months_remaining,
        "total_months": total_months,
        "months_elapsed": months_elapsed,
        "pct_elapsed": pct_elapsed,
        "months": all_months,
        "cumulative_actuals": cum_actuals,
        "cumulative_forecast": cum_forecast,
        "budget_line": budget_line,
        "total_budget": total_budget,
        "total_eac": total_eac,
        "variance": total_budget - total_eac,
    }
