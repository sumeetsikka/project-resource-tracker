"""
Seed script: generates data/Sample Resource Tracker.xlsm (saved as .xlsx internally).
Usage:
    python seed_sample_data.py --rus 5 --start-fy 2024 --num-fys 4 --seed 42
"""
import argparse
import os
import random
import sys
from datetime import datetime, date

try:
    from faker import Faker
    _FAKER_AVAILABLE = True
except ImportError:
    _FAKER_AVAILABLE = False

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ---------------------------------------------------------------------------
# Hard-coded name pool (fallback when Faker not available)
# ---------------------------------------------------------------------------
FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Barbara", "David", "Elizabeth", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Lisa", "Daniel", "Nancy",
    "Matthew", "Betty", "Anthony", "Margaret", "Mark", "Sandra", "Donald", "Ashley",
    "Steven", "Dorothy", "Paul", "Kimberly", "Andrew", "Emily", "Kenneth", "Donna",
    "Joshua", "Michelle", "Kevin", "Carol", "Brian", "Amanda", "George", "Melissa",
    "Timothy", "Deborah", "Ronald", "Stephanie", "Edward", "Rebecca", "Jason", "Laura",
    "Jeffrey", "Sharon", "Ryan", "Cynthia", "Jacob", "Kathleen", "Gary", "Amy",
    "Nicholas", "Angela", "Eric", "Shirley", "Jonathan", "Anna", "Stephen", "Brenda",
    "Larry", "Pamela", "Justin", "Emma", "Scott", "Nicole", "Brandon", "Helen",
    "Benjamin", "Samantha", "Samuel", "Katherine", "Frank", "Christine", "Gregory",
    "Debra", "Raymond", "Rachel", "Alexander", "Carolyn", "Patrick", "Janet",
    "Jack", "Catherine", "Dennis", "Maria", "Jerry", "Heather", "Tyler", "Diane",
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker",
    "Young", "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores",
    "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
    "Carter", "Roberts", "Gomez", "Phillips", "Evans", "Turner", "Diaz", "Parker",
    "Cruz", "Edwards", "Collins", "Reyes", "Stewart", "Morris", "Morales", "Murphy",
    "Cook", "Rogers", "Gutierrez", "Ortiz", "Morgan", "Cooper", "Peterson", "Bailey",
    "Reed", "Kelly", "Howard", "Ramos", "Kim", "Cox", "Ward", "Richardson", "Watson",
    "Brooks", "Chavez", "Wood", "James", "Bennett", "Gray", "Mendoza", "Ruiz",
    "Hughes", "Price", "Alvarez", "Castillo", "Sanders", "Patel", "Myers", "Long",
    "Ross", "Foster", "Jimenez", "Powell", "Jenkins", "Perry", "Russell", "Sullivan",
]

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
RU_NAMES = {
    "RU001": "Platform Modernization",
    "RU002": "Security Hardening",
    "RU003": "Cloud Migration",
    "RU004": "Data Pipeline",
    "RU005": "DevOps Transformation",
}
RU_BUDGETS = {
    "RU001": 8_000_000,
    "RU002": 6_000_000,
    "RU003": 12_000_000,
    "RU004": 5_000_000,
    "RU005": 10_000_000,
}
# variance factors applied as: actual = baseline * (1 + vf)
# Positive vf = over budget (spending more than plan), negative = under budget.
# Values exaggerated for demo data story.
RU_VARIANCE_FACTOR = {
    "RU001":  0.25,   # amber — Platform Modernization 25% over budget
    "RU002": -0.05,   # green — Security Hardening 5% under budget
    "RU003":  0.50,   # red   — Cloud Migration 50% over budget
    "RU004": -0.08,   # green — Data Pipeline 8% under budget
    "RU005":  0.12,   # amber — DevOps Transformation 12% over budget
}
PHASES = ["Build", "Run", "Plan", "Stabilize"]
LEVELS = ["4-Manager", "5-Consultant", "6-Analyst", "7-Associate", "8-Specialist"]
LCR_BY_LEVEL = {
    "4-Manager": 180,
    "5-Consultant": 140,
    "6-Analyst": 100,
    "7-Associate": 75,
    "8-Specialist": 120,
}
COUNTRIES = ["AU", "IN", "PH", "US"]
COUNTRY_WEIGHTS = [0.30, 0.40, 0.20, 0.10]
LEVEL_WEIGHTS = [0.15, 0.25, 0.30, 0.20, 0.10]
PM_NAMES = ["Alice Chen", "Bob Thornton", "Carol Singh", "Derek Walsh", "Eva Kowalski"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_fy(month: str) -> str:
    y, m = int(month[:4]), int(month[5:7])
    return f"FY{y + 1}" if m >= 9 else f"FY{y}"


def month_range(start_fy: int, num_fys: int):
    """Return list of YYYY-MM strings covering num_fys starting from start_fy."""
    months = []
    # FY starts in September, so FY2024 = Sep2023-Aug2024
    start_year = start_fy - 1
    start_month = 9
    y, m = start_year, start_month
    total = num_fys * 12
    for _ in range(total):
        months.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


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


def months_elapsed_in_fy(month: str) -> int:
    """How many months into the FY (1-12)."""
    m = int(month[5:7])
    if m >= 9:
        return m - 8
    else:
        return m + 4


def fy_months(fy_year: int) -> list:
    """Return all 12 months in a given FY."""
    start_year = fy_year - 1
    start_month = 9
    months = []
    y, m = start_year, start_month
    for _ in range(12):
        months.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


def header_style(ws, row, col, value, bold=True, bg_color="4472C4", font_color="FFFFFF"):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = Font(bold=bold, color=font_color)
    cell.fill = PatternFill("solid", fgColor=bg_color)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    return cell


def money_cell(ws, row, col, value):
    cell = ws.cell(row=row, column=col, value=value)
    cell.number_format = '$#,##0'
    return cell


def ru_name_for(n: int) -> str:
    key = f"RU{n:03d}"
    if key in RU_NAMES:
        return RU_NAMES[key]
    return f"Initiative {n}"


def ru_budget_for(n: int, base_budgets: dict) -> float:
    key = f"RU{n:03d}"
    if key in base_budgets:
        return base_budgets[key]
    # Scale: alternate between $5M–$15M
    return [8_000_000, 6_000_000, 12_000_000, 5_000_000, 10_000_000][(n - 1) % 5]


def ru_variance_factor_for(n: int) -> float:
    key = f"RU{n:03d}"
    if key in RU_VARIANCE_FACTOR:
        return RU_VARIANCE_FACTOR[key]
    return random.uniform(-0.1, 0.05)


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------
def generate_workbook(rus=5, start_fy=2024, num_fys=4, seed=42, output_path=None) -> str:
    random.seed(seed)
    rng = random.Random(seed)

    if _FAKER_AVAILABLE:
        fake = Faker()
        Faker.seed(seed)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)

    if output_path is None:
        output_path = os.path.join(data_dir, "Sample Resource Tracker.xlsm")

    all_months = month_range(start_fy, num_fys)
    current_month = "2026-04"
    num_rus = rus

    # ----------------------------------------------------------------
    # Build RU metadata
    # ----------------------------------------------------------------
    ru_ids = [f"RU{i:03d}" for i in range(1, num_rus + 1)]
    ru_meta = {}
    for i, ru_id in enumerate(ru_ids):
        n = i + 1
        budget = ru_budget_for(n, RU_BUDGETS)
        vf = ru_variance_factor_for(n)
        ru_meta[ru_id] = {
            "name": ru_name_for(n),
            "phase": PHASES[i % len(PHASES)],
            "pm": PM_NAMES[i % len(PM_NAMES)],
            "budget": budget,
            "variance_factor": vf,
        }

    # ----------------------------------------------------------------
    # Generate resources
    # ----------------------------------------------------------------
    total_resources = max(80, rus * 16)
    resources_per_ru = {ru_id: [] for ru_id in ru_ids}
    all_resources = []
    used_eids = set()

    # distribute resources
    per_ru_count = total_resources // num_rus
    resource_idx = 0

    for ru_id in ru_ids:
        count = per_ru_count + (1 if resource_idx < total_resources % num_rus else 0)
        resource_idx += 1
        for j in range(count):
            # Generate name
            if _FAKER_AVAILABLE:
                first = fake.first_name()
                last = fake.last_name()
            else:
                first = rng.choice(FIRST_NAMES)
                last = rng.choice(LAST_NAMES)
            name = f"{first} {last}"

            # Enterprise ID
            eid_base = f"{first[:2].upper()}{last[:3].upper()}"
            eid = eid_base
            counter = 1
            while eid in used_eids:
                eid = f"{eid_base}{counter}"
                counter += 1
            used_eids.add(eid)

            level = rng.choices(LEVELS, weights=LEVEL_WEIGHTS, k=1)[0]
            country = rng.choices(COUNTRIES, weights=COUNTRY_WEIGHTS, k=1)[0]
            lcr = LCR_BY_LEVEL[level]
            # add some variation
            lcr = lcr * rng.uniform(0.9, 1.15)
            lcr = round(lcr, 2)

            # Subcontractor: 12%
            is_sc = rng.random() < 0.12
            role_suffix = " (SC)" if is_sc else ""
            role = level.split("-", 1)[1] + role_suffix

            # Status distribution: 75% Active, 8% Rolling Off, 5% Vacancy, 12% Active-SC
            r = rng.random()
            if is_sc:
                status = "Active-SC"
                start_date = add_months(all_months[0], rng.randint(0, 3))
                end_date = add_months(current_month, rng.randint(6, 24))
            elif r < 0.75:
                status = "Active"
                start_date = add_months(all_months[0], rng.randint(0, 6))
                end_date = add_months(all_months[-1], 0)
            elif r < 0.83:
                status = "Rolling Off"
                start_date = add_months(all_months[0], rng.randint(0, 6))
                end_date = add_months(current_month, rng.randint(1, 12))
            else:
                status = "Vacancy"
                start_date = add_months(current_month, rng.randint(1, 6))
                end_date = add_months(all_months[-1], 0)

            res = {
                "enterprise_id": eid,
                "name": name,
                "role": role,
                "level": level,
                "country": country,
                "lcr": lcr,
                "status": status,
                "start_date": start_date,
                "end_date": end_date,
                "ru_id": ru_id,
                "monthly_hours": {},
                "monthly_cost": {},
            }
            resources_per_ru[ru_id].append(res)
            all_resources.append(res)

    # ----------------------------------------------------------------
    # Cross-RU sharing: pick ~10% of Active senior resources (Manager/Consultant)
    # and share them with a second RU. Same enterprise_id, different ru_id row.
    # ----------------------------------------------------------------
    if num_rus > 1:
        senior = [r for r in all_resources
                  if r["status"] == "Active"
                  and r["level"] in ("4-Manager", "5-Consultant")]
        share_count = max(3, min(10, len(senior) // 8))
        rng.shuffle(senior)
        for src in senior[:share_count]:
            other_ru = rng.choice([rid for rid in ru_ids if rid != src["ru_id"]])
            shared = {
                **src,
                "ru_id": other_ru,
                "monthly_hours": {},
                "monthly_cost": {},
            }
            resources_per_ru[other_ru].append(shared)
            all_resources.append(shared)

    # ----------------------------------------------------------------
    # Generate monthly hours and costs per resource
    # ----------------------------------------------------------------
    for res in all_resources:
        for month in all_months:
            if month < res["start_date"] or month > res["end_date"]:
                continue
            if res["status"] == "Vacancy" and month >= res["start_date"]:
                # vacancy — plan hours but no actuals
                hours = rng.uniform(140, 168)
                res["monthly_hours"][month] = round(hours, 1)
                res["monthly_cost"][month] = round(hours * res["lcr"], 2)
            else:
                hours = rng.uniform(130, 176)
                res["monthly_hours"][month] = round(hours, 1)
                res["monthly_cost"][month] = round(hours * res["lcr"], 2)

    # ----------------------------------------------------------------
    # Compute baseline and actual monthly costs per RU
    # ----------------------------------------------------------------
    # Baseline: sum of planned costs per month per RU
    baseline_data = {ru_id: {} for ru_id in ru_ids}
    for ru_id in ru_ids:
        for month in all_months:
            total_cost = sum(
                res["monthly_cost"].get(month, 0)
                for res in resources_per_ru[ru_id]
            )
            baseline_data[ru_id][month] = round(total_cost, 2)

    # Actuals: apply variance factor for past months
    actual_data = {ru_id: {} for ru_id in ru_ids}
    for ru_id in ru_ids:
        vf = ru_meta[ru_id]["variance_factor"]
        for month in all_months:
            if month < current_month:
                # Past: actuals with some noise
                noise = rng.uniform(1 + vf - 0.02, 1 + vf + 0.02)
                actual_data[ru_id][month] = round(baseline_data[ru_id][month] * noise, 2)
            else:
                actual_data[ru_id][month] = 0.0

    # Forecast: for current and future months
    forecast_data = {ru_id: {} for ru_id in ru_ids}
    for ru_id in ru_ids:
        vf = ru_meta[ru_id]["variance_factor"]
        for month in all_months:
            if month >= current_month:
                noise = rng.uniform(1 + vf - 0.01, 1 + vf + 0.01)
                forecast_data[ru_id][month] = round(baseline_data[ru_id][month] * noise, 2)
            else:
                forecast_data[ru_id][month] = 0.0

    # ----------------------------------------------------------------
    # FY breakdowns
    # ----------------------------------------------------------------
    fy_years = list(range(start_fy, start_fy + num_fys))
    fy_labels = [f"FY{y}" for y in fy_years]

    def fy_budget(ru_id, fy_label):
        fy_year = int(fy_label[2:])
        months = fy_months(fy_year)
        return sum(baseline_data[ru_id].get(m, 0) for m in months if m in all_months)

    def fy_actuals(ru_id, fy_label):
        fy_year = int(fy_label[2:])
        months = fy_months(fy_year)
        return sum(actual_data[ru_id].get(m, 0) for m in months if m in all_months)

    def fy_forecast(ru_id, fy_label):
        fy_year = int(fy_label[2:])
        months = fy_months(fy_year)
        return sum(forecast_data[ru_id].get(m, 0) for m in months if m in all_months)

    # ----------------------------------------------------------------
    # Create workbook
    # ----------------------------------------------------------------
    wb = openpyxl.Workbook()
    # Remove default sheet
    wb.remove(wb.active)

    # ================================================================
    # Sheet 1: Summary
    # ================================================================
    ws_summary = wb.create_sheet("Summary")

    summary_cols = [
        "RU ID", "Total Variance", "Actuals+Forecast", "Total Budget",
        "FY1 Variance", "FY1 Actuals", "FY1 Budget",
        "FY2 Variance", "FY2 Actuals", "FY2 Budget",
        "FY3 Variance", "FY3 Actuals", "FY3 Budget",
        "FY4 Variance", "FY4 Actuals", "FY4 Budget",
    ]
    for c, col_name in enumerate(summary_cols, start=1):
        header_style(ws_summary, 1, c, col_name)

    totals = {k: 0 for k in summary_cols}
    for row_idx, ru_id in enumerate(ru_ids, start=2):
        budget = sum(baseline_data[ru_id].values())
        actuals_plus_forecast = (
            sum(v for m, v in actual_data[ru_id].items() if m < current_month) +
            sum(v for m, v in forecast_data[ru_id].items() if m >= current_month)
        )
        total_variance = budget - actuals_plus_forecast

        row_data = [ru_id, total_variance, actuals_plus_forecast, budget]
        for fy_label in fy_labels[:4]:
            b = fy_budget(ru_id, fy_label)
            a = fy_actuals(ru_id, fy_label)
            f = fy_forecast(ru_id, fy_label)
            eac = a + f
            variance = b - eac
            row_data.extend([variance, eac, b])

        for c, val in enumerate(row_data, start=1):
            cell = ws_summary.cell(row=row_idx, column=c, value=val)
            if c > 1:
                cell.number_format = '$#,##0'

        # accumulate totals
        totals["Total Variance"] = totals.get("Total Variance", 0) + total_variance
        totals["Actuals+Forecast"] = totals.get("Actuals+Forecast", 0) + actuals_plus_forecast
        totals["Total Budget"] = totals.get("Total Budget", 0) + budget

    # Total row
    total_row = len(ru_ids) + 2
    ws_summary.cell(row=total_row, column=1, value="Total").font = Font(bold=True)
    for c in range(2, len(summary_cols) + 1):
        total = sum(
            ws_summary.cell(row=r, column=c).value or 0
            for r in range(2, total_row)
        )
        cell = ws_summary.cell(row=total_row, column=c, value=total)
        cell.number_format = '$#,##0'
        cell.font = Font(bold=True)

    ws_summary.column_dimensions["A"].width = 12

    # ================================================================
    # Sheet 2: Baseline
    # ================================================================
    ws_baseline = wb.create_sheet("Baseline")
    ws_baseline.cell(row=1, column=1, value="RU ID").font = Font(bold=True)
    for c, month in enumerate(all_months, start=2):
        cell = ws_baseline.cell(row=1, column=c, value=month)
        cell.font = Font(bold=True)

    for row_idx, ru_id in enumerate(ru_ids, start=2):
        ws_baseline.cell(row=row_idx, column=1, value=ru_id)
        for c, month in enumerate(all_months, start=2):
            cell = ws_baseline.cell(row=row_idx, column=c, value=baseline_data[ru_id].get(month, 0))
            cell.number_format = '$#,##0'

    # ================================================================
    # Sheet 3: Resource Roster
    # ================================================================
    ws_roster = wb.create_sheet("Resource Roster")
    roster_cols = ["Enterprise ID", "Name", "Role", "Level", "Country", "LCR ($/hr)", "Status", "Start Date", "End Date"]
    for c, col_name in enumerate(roster_cols, start=1):
        header_style(ws_roster, 1, c, col_name)

    for row_idx, res in enumerate(all_resources, start=2):
        ws_roster.cell(row=row_idx, column=1, value=res["enterprise_id"])
        ws_roster.cell(row=row_idx, column=2, value=res["name"])
        ws_roster.cell(row=row_idx, column=3, value=res["role"])
        ws_roster.cell(row=row_idx, column=4, value=res["level"])
        ws_roster.cell(row=row_idx, column=5, value=res["country"])
        ws_roster.cell(row=row_idx, column=6, value=res["lcr"])
        ws_roster.cell(row=row_idx, column=7, value=res["status"])
        ws_roster.cell(row=row_idx, column=8, value=res["start_date"])
        ws_roster.cell(row=row_idx, column=9, value=res["end_date"])

    # ================================================================
    # Sheet 4: Actual Payroll
    # ================================================================
    ws_payroll = wb.create_sheet("Actual Payroll")
    # Header: RU ID, Phase, Enterprise ID, then YYYY-MM, YYYY-MM_cost alternating
    payroll_header = ["RU ID", "Phase", "Enterprise ID"]
    for month in all_months:
        payroll_header.append(month)
        payroll_header.append(f"{month}_cost")

    for c, col_name in enumerate(payroll_header, start=1):
        cell = ws_payroll.cell(row=1, column=c, value=col_name)
        cell.font = Font(bold=True)

    row_idx = 2
    for ru_id in ru_ids:
        phase = ru_meta[ru_id]["phase"]
        for res in resources_per_ru[ru_id]:
            ws_payroll.cell(row=row_idx, column=1, value=ru_id)
            ws_payroll.cell(row=row_idx, column=2, value=phase)
            ws_payroll.cell(row=row_idx, column=3, value=res["enterprise_id"])
            for c_offset, month in enumerate(all_months):
                base_col = 4 + c_offset * 2
                hours = res["monthly_hours"].get(month, 0)
                cost = res["monthly_cost"].get(month, 0)
                # Apply actual variance for past months
                if month < current_month and hours > 0:
                    vf = ru_meta[ru_id]["variance_factor"]
                    noise = random.uniform(1 + vf - 0.02, 1 + vf + 0.02)
                    hours = round(hours * noise, 1)
                    cost = round(hours * res["lcr"], 2)
                ws_payroll.cell(row=row_idx, column=base_col, value=hours if hours > 0 else None)
                ws_payroll.cell(row=row_idx, column=base_col + 1, value=cost if cost > 0 else None)
            row_idx += 1

    # ================================================================
    # Sheet 5: Approved Changes
    # ================================================================
    ws_changes = wb.create_sheet("Approved Changes")
    changes_cols = ["Change ID", "RU ID", "Description", "Cost Impact", "Approved Date"]
    for c, col_name in enumerate(changes_cols, start=1):
        header_style(ws_changes, 1, c, col_name)

    change_descriptions = [
        "Scope extension – additional integration work",
        "Rate card revision for offshore resources",
        "Additional security testing phase",
        "Delayed start – resource mobilisation",
        "New requirement: compliance reporting module",
        "Vendor contract amendment",
        "Additional QA resources for UAT",
        "Budget reallocation from contingency",
        "Infrastructure cost increase",
        "Change in technology stack",
    ]
    for i in range(15):
        ru_id = rng.choice(ru_ids)
        change_month = rng.choice([m for m in all_months if m < current_month])
        impact = rng.uniform(-500_000, 800_000)
        ws_changes.cell(row=i + 2, column=1, value=f"CHG{i + 1:03d}")
        ws_changes.cell(row=i + 2, column=2, value=ru_id)
        ws_changes.cell(row=i + 2, column=3, value=rng.choice(change_descriptions))
        ws_changes.cell(row=i + 2, column=4, value=round(impact, 0)).number_format = '$#,##0'
        ws_changes.cell(row=i + 2, column=5, value=change_month)

    # ================================================================
    # Sheets 6+: One sheet per RU
    # ================================================================
    for ru_id in ru_ids:
        ws = wb.create_sheet(ru_id)
        meta = ru_meta[ru_id]
        budget = sum(baseline_data[ru_id].values())
        total_actuals = sum(v for m, v in actual_data[ru_id].items() if m < current_month)
        total_forecast = sum(v for m, v in forecast_data[ru_id].items() if m >= current_month)
        total_eac = total_actuals + total_forecast
        total_variance = budget - total_eac

        # Header block (rows 1–15)
        def kv(row, key, value):
            ws.cell(row=row, column=1, value=key).font = Font(bold=True)
            cell = ws.cell(row=row, column=2, value=value)
            return cell

        kv(1, "RU ID", ru_id)
        kv(2, "Name", meta["name"])
        kv(3, "Phase", meta["phase"])
        kv(4, "Project Manager", meta["pm"])
        cell_budget = kv(5, "Total Budget", budget)
        cell_budget.number_format = '$#,##0'
        cell_fc = kv(6, "Total Forecast", total_eac)
        cell_fc.number_format = '$#,##0'
        cell_var = kv(7, "Variance", total_variance)
        cell_var.number_format = '$#,##0'

        # FY rows
        fy_row_map = {
            fy_labels[0]: (8, 9, 10),   # FY1: Budget row 8, Actuals row 9, Forecast row 10
            fy_labels[1]: (11, 12, 13),
            fy_labels[2]: (14, 15, None),
        }
        for fy_label, (br, ar, fr) in fy_row_map.items():
            b = fy_budget(ru_id, fy_label)
            a = fy_actuals(ru_id, fy_label)
            f = fy_forecast(ru_id, fy_label)

            ws.cell(row=br, column=1, value=f"{fy_label} Budget").font = Font(bold=True)
            c = ws.cell(row=br, column=2, value=b)
            c.number_format = '$#,##0'

            ws.cell(row=ar, column=1, value=f"{fy_label} Actuals").font = Font(bold=True)
            c = ws.cell(row=ar, column=2, value=a)
            c.number_format = '$#,##0'

            if fr:
                ws.cell(row=fr, column=1, value=f"{fy_label} Forecast").font = Font(bold=True)
                c = ws.cell(row=fr, column=2, value=f)
                c.number_format = '$#,##0'

        # Row 17: Resource block header
        res_header_row = 17
        res_cols = ["Enterprise ID", "Name", "Role", "Level", "Country", "LCR ($/hr)"]
        res_col_offset = len(res_cols) + 1
        for c, col_name in enumerate(res_cols, start=1):
            header_style(ws, res_header_row, c, col_name, bg_color="2E75B6")
        for c_offset, month in enumerate(all_months):
            header_style(ws, res_header_row, res_col_offset + c_offset, month, bg_color="2E75B6")

        # Rows 18+: resources
        ru_resources = resources_per_ru[ru_id]
        for r_idx, res in enumerate(ru_resources):
            row = res_header_row + 1 + r_idx
            ws.cell(row=row, column=1, value=res["enterprise_id"])
            ws.cell(row=row, column=2, value=res["name"])
            ws.cell(row=row, column=3, value=res["role"])
            ws.cell(row=row, column=4, value=res["level"])
            ws.cell(row=row, column=5, value=res["country"])
            ws.cell(row=row, column=6, value=res["lcr"])
            for c_offset, month in enumerate(all_months):
                hours = res["monthly_hours"].get(month, None)
                if hours:
                    if month < current_month:
                        vf = meta["variance_factor"]
                        noise = random.uniform(1 + vf - 0.02, 1 + vf + 0.02)
                        hours = round(hours * noise, 1)
                ws.cell(row=row, column=res_col_offset + c_offset, value=hours)

        # Monthly summary block (2 blank rows after resources)
        summary_header_row = res_header_row + 1 + len(ru_resources) + 2
        summary_cols_list = ["Month", "Baseline", "EAC", "Actuals", "Variance"]
        for c, col_name in enumerate(summary_cols_list, start=1):
            header_style(ws, summary_header_row, c, col_name, bg_color="70AD47")

        for s_idx, month in enumerate(all_months):
            row = summary_header_row + 1 + s_idx
            baseline_val = baseline_data[ru_id].get(month, 0)
            actuals_val = actual_data[ru_id].get(month, 0) if month < current_month else 0
            forecast_val = forecast_data[ru_id].get(month, 0) if month >= current_month else 0
            eac_val = actuals_val + forecast_val
            variance_val = baseline_val - eac_val

            ws.cell(row=row, column=1, value=month)
            cell_b = ws.cell(row=row, column=2, value=baseline_val)
            cell_b.number_format = '$#,##0'
            cell_e = ws.cell(row=row, column=3, value=eac_val)
            cell_e.number_format = '$#,##0'
            cell_a = ws.cell(row=row, column=4, value=actuals_val)
            cell_a.number_format = '$#,##0'
            cell_v = ws.cell(row=row, column=5, value=variance_val)
            cell_v.number_format = '$#,##0'

    # ----------------------------------------------------------------
    # Save
    # ----------------------------------------------------------------
    wb.save(output_path)
    print(f"Generated: {output_path}")
    return output_path


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Sample Resource Tracker workbook")
    parser.add_argument("--rus", type=int, default=5, help="Number of RUs")
    parser.add_argument("--start-fy", type=int, default=2024, help="Starting fiscal year")
    parser.add_argument("--num-fys", type=int, default=4, help="Number of fiscal years")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--output", type=str, default=None, help="Output path")
    args = parser.parse_args()

    path = generate_workbook(
        rus=args.rus,
        start_fy=args.start_fy,
        num_fys=args.num_fys,
        seed=args.seed,
        output_path=args.output,
    )
    print(f"Done: {path}")
