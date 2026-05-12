#!/usr/bin/env python3
"""
Generate a realistic sample Excel workbook for the Resource & Cost Tracker.

Project scenario: "Digital Transformation Program" — a 3-year IT transformation
for a large enterprise, running from July 2025 to June 2028 (FY26-FY28).

Requirements:
    pip install openpyxl

Usage:
    python generate_sample.py
    python generate_sample.py --output my_sample.xlsx
"""

import argparse
import datetime
import math
import random
import sys
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
    from openpyxl.utils import get_column_letter
except ImportError:
    print("ERROR: openpyxl is required. Install it with:")
    print("  pip install openpyxl")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Style constants (matching generate_template.py)
# ---------------------------------------------------------------------------

HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=10)
TITLE_FONT = Font(bold=True, size=14, color="1F4E79")
SUBTITLE_FONT = Font(bold=True, size=11, color="1F4E79")
LABEL_FONT = Font(bold=True, size=10)
MONEY_FORMAT = '$#,##0'
MONEY_FORMAT_DECIMAL = '$#,##0.00'
HOURS_FORMAT = '#,##0.0'
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)
TOTAL_FILL = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
TOTAL_FONT = Font(bold=True, size=10)

# How-to-Customize sheet styles
SECTION_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
SECTION_FONT = Font(bold=True, size=14, color="FFFFFF")
DO_FILL = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
DONT_FILL = PatternFill(start_color="FCE4EC", end_color="FCE4EC", fill_type="solid")
TIP_FILL = PatternFill(start_color="DEEAF6", end_color="DEEAF6", fill_type="solid")
STEP_FONT = Font(bold=True, size=11, color="1F4E79")
BODY_FONT = Font(size=10)
WRAP_ALIGN = Alignment(wrap_text=True, vertical="top")


# ---------------------------------------------------------------------------
# Data constants
# ---------------------------------------------------------------------------

START_DATE = "2025-07"
DURATION_MONTHS = 36  # Jul 2025 - Jun 2028

# Work packages
WP_DEFS = [
    {"id": "WP-CLOUD",    "name": "Cloud Migration",          "total_ode": 4_200_000, "status": "Slightly Over Budget", "fy_split": [0.45, 0.40, 0.15], "eac_factor": 1.04},
    {"id": "WP-DATA",     "name": "Data Platform",            "total_ode": 3_100_000, "status": "On Budget",            "fy_split": [0.30, 0.45, 0.25], "eac_factor": 1.00},
    {"id": "WP-SECURITY", "name": "Cyber Security Uplift",    "total_ode": 2_800_000, "status": "Under Budget",         "fy_split": [0.35, 0.40, 0.25], "eac_factor": 0.93},
    {"id": "WP-DEVOPS",   "name": "DevOps & Automation",      "total_ode": 1_900_000, "status": "On Budget",            "fy_split": [0.25, 0.45, 0.30], "eac_factor": 1.01},
    {"id": "WP-LEGACY",   "name": "Legacy Decommission",      "total_ode": 2_400_000, "status": "Over Budget",          "fy_split": [0.20, 0.50, 0.30], "eac_factor": 1.12},
    {"id": "WP-UX",       "name": "Digital Experience",       "total_ode": 1_600_000, "status": "Under Budget",         "fy_split": [0.35, 0.40, 0.25], "eac_factor": 0.91},
    {"id": "WP-INFRA",    "name": "Infrastructure Refresh",   "total_ode": 3_500_000, "status": "Slightly Over Budget", "fy_split": [0.50, 0.35, 0.15], "eac_factor": 1.05},
    {"id": "WP-PMO",      "name": "Program Management",       "total_ode": 1_200_000, "status": "On Budget",            "fy_split": [0.33, 0.34, 0.33], "eac_factor": 1.00},
]

# Resource pool (40 people)
FIRST_NAMES = [
    "James", "Sarah", "Michael", "Emma", "David", "Olivia", "Daniel", "Sophia",
    "Andrew", "Isabella", "Thomas", "Mia", "Robert", "Charlotte", "William",
    "Amelia", "Christopher", "Harper", "Matthew", "Evelyn", "Joshua", "Abigail",
    "Ryan", "Emily", "Nathan", "Chloe", "Benjamin", "Grace", "Samuel", "Lily",
    "Alexander", "Zoe", "Nicholas", "Hannah", "Jonathan", "Aria", "Patrick",
    "Scarlett", "Peter", "Nora",
]

LAST_NAMES = [
    "Mitchell", "Chen", "Patel", "O'Brien", "Nakamura", "Singh", "Williams",
    "Rodriguez", "Kim", "Fernandez", "Thompson", "Gupta", "Anderson", "Reyes",
    "Clark", "Sharma", "Walker", "Santos", "Wright", "Kumar", "Scott", "Nguyen",
    "Turner", "Lopez", "Phillips", "Tanaka", "Campbell", "Morales", "Parker",
    "Desai", "Evans", "Martinez", "Morris", "Chandra", "Hughes", "Park",
    "Stewart", "Rossi", "Murphy", "Kapoor",
]

LEVELS = [
    {"name": "11-Analyst",              "rate_range": (85, 100)},
    {"name": "10-Senior Analyst",       "rate_range": (110, 125)},
    {"name": "9-Consultant",            "rate_range": (130, 150)},
    {"name": "8-Senior Consultant",     "rate_range": (155, 175)},
    {"name": "7-Manager",              "rate_range": (180, 210)},
    {"name": "6-Senior Manager",       "rate_range": (220, 260)},
    {"name": "5-Associate Director",   "rate_range": (280, 320)},
]

CITIES = [
    {"city": "Sydney",     "country": "Australia",    "profile": "Onshore"},
    {"city": "Melbourne",  "country": "Australia",    "profile": "Onshore"},
    {"city": "Canberra",   "country": "Australia",    "profile": "Onshore"},
    {"city": "Brisbane",   "country": "Australia",    "profile": "Onshore"},
    {"city": "Adelaide",   "country": "Australia",    "profile": "Onshore"},
    {"city": "Manila",     "country": "Philippines",  "profile": "Offshore"},
    {"city": "Bangalore",  "country": "India",        "profile": "Offshore"},
]

CAREER_TRACKS = ["Consulting", "Technology", "Strategy"]

# Roles by WP
WP_ROLES = {
    "WP-CLOUD": [
        {"role": "Cloud Migration Lead",      "level_idx": 5, "city_idx": 0, "hours_type": "full",  "start": 0, "end": 30},
        {"role": "Cloud Architect",            "level_idx": 4, "city_idx": 1, "hours_type": "full",  "start": 0, "end": 28},
        {"role": "Cloud Engineer",             "level_idx": 3, "city_idx": 6, "hours_type": "full",  "start": 2, "end": 26},
        {"role": "DevOps Engineer",            "level_idx": 2, "city_idx": 5, "hours_type": "full",  "start": 3, "end": 24},
        {"role": "Platform Engineer",          "level_idx": 2, "city_idx": 6, "hours_type": "full",  "start": 4, "end": 28},
        {"role": "Cloud Analyst",              "level_idx": 0, "city_idx": 5, "hours_type": "part",  "start": 0, "end": 20},
        {"role": "Test Engineer",              "level_idx": 1, "city_idx": 5, "hours_type": "part",  "start": 6, "end": 24},
    ],
    "WP-DATA": [
        {"role": "Data Platform Lead",        "level_idx": 5, "city_idx": 1, "hours_type": "full",  "start": 0, "end": 34},
        {"role": "Data Engineer",              "level_idx": 3, "city_idx": 6, "hours_type": "full",  "start": 2, "end": 30},
        {"role": "Data Architect",             "level_idx": 4, "city_idx": 0, "hours_type": "part",  "start": 0, "end": 18},
        {"role": "Analytics Developer",        "level_idx": 2, "city_idx": 5, "hours_type": "full",  "start": 6, "end": 32},
        {"role": "Data Analyst",               "level_idx": 0, "city_idx": 5, "hours_type": "part",  "start": 4, "end": 28},
    ],
    "WP-SECURITY": [
        {"role": "Security Lead",             "level_idx": 5, "city_idx": 2, "hours_type": "full",  "start": 0, "end": 35},
        {"role": "Security Architect",         "level_idx": 4, "city_idx": 0, "hours_type": "part",  "start": 0, "end": 24},
        {"role": "Penetration Tester",         "level_idx": 3, "city_idx": 6, "hours_type": "part",  "start": 6, "end": 30},
        {"role": "SOC Analyst",                "level_idx": 1, "city_idx": 5, "hours_type": "full",  "start": 3, "end": 35},
    ],
    "WP-DEVOPS": [
        {"role": "DevOps Lead",               "level_idx": 4, "city_idx": 1, "hours_type": "full",  "start": 0, "end": 35},
        {"role": "CI/CD Engineer",             "level_idx": 2, "city_idx": 6, "hours_type": "full",  "start": 2, "end": 30},
        {"role": "SRE Engineer",               "level_idx": 3, "city_idx": 5, "hours_type": "full",  "start": 4, "end": 34},
        {"role": "Automation Analyst",         "level_idx": 0, "city_idx": 5, "hours_type": "part",  "start": 6, "end": 28},
    ],
    "WP-LEGACY": [
        {"role": "Decommission Manager",      "level_idx": 4, "city_idx": 0, "hours_type": "full",  "start": 0, "end": 35},
        {"role": "Legacy Systems Analyst",     "level_idx": 1, "city_idx": 3, "hours_type": "full",  "start": 0, "end": 32},
        {"role": "Migration Developer",        "level_idx": 2, "city_idx": 6, "hours_type": "full",  "start": 4, "end": 30},
        {"role": "Data Migration Specialist",  "level_idx": 3, "city_idx": 6, "hours_type": "full",  "start": 6, "end": 28},
        {"role": "QA Tester",                  "level_idx": 0, "city_idx": 5, "hours_type": "part",  "start": 8, "end": 30},
    ],
    "WP-UX": [
        {"role": "UX Lead",                   "level_idx": 5, "city_idx": 1, "hours_type": "full",  "start": 0, "end": 28},
        {"role": "UX Designer",               "level_idx": 2, "city_idx": 0, "hours_type": "full",  "start": 2, "end": 26},
        {"role": "Frontend Developer",         "level_idx": 3, "city_idx": 6, "hours_type": "full",  "start": 4, "end": 28},
    ],
    "WP-INFRA": [
        {"role": "Infrastructure Lead",       "level_idx": 6, "city_idx": 0, "hours_type": "full",  "start": 0, "end": 30},
        {"role": "Network Engineer",           "level_idx": 3, "city_idx": 2, "hours_type": "full",  "start": 0, "end": 24},
        {"role": "Systems Engineer",           "level_idx": 3, "city_idx": 1, "hours_type": "full",  "start": 2, "end": 26},
        {"role": "Storage Specialist",         "level_idx": 2, "city_idx": 6, "hours_type": "full",  "start": 4, "end": 22},
        {"role": "Infra Analyst",              "level_idx": 0, "city_idx": 5, "hours_type": "part",  "start": 0, "end": 20},
        {"role": "DC Technician",              "level_idx": 1, "city_idx": 4, "hours_type": "part",  "start": 6, "end": 18},
    ],
    "WP-PMO": [
        {"role": "Program Director",          "level_idx": 6, "city_idx": 0, "hours_type": "part",  "start": 0, "end": 35},
        {"role": "Project Manager",            "level_idx": 4, "city_idx": 1, "hours_type": "full",  "start": 0, "end": 35},
        {"role": "PMO Analyst",                "level_idx": 1, "city_idx": 3, "hours_type": "full",  "start": 0, "end": 35},
    ],
}

# Change requests
CHANGE_REQUESTS = [
    {"id": "CR-001", "date": datetime.datetime(2025, 11, 15), "wp": "WP-CLOUD",    "desc": "Additional cloud security tooling - WAF and CASB integration",     "impact": 180_000,  "status": "Approved",  "approver": "Sarah Mitchell"},
    {"id": "CR-002", "date": datetime.datetime(2026, 1, 22),  "wp": "WP-LEGACY",   "desc": "Extended legacy system support - SAP ECC maintenance window",       "impact": 95_000,   "status": "Approved",  "approver": "David Patel"},
    {"id": "CR-003", "date": datetime.datetime(2026, 2, 10),  "wp": "WP-UX",       "desc": "Reduced UX scope - Phase 2 mobile app deferred to FY28",            "impact": -120_000, "status": "Approved",  "approver": "Emma O'Brien"},
    {"id": "CR-004", "date": datetime.datetime(2026, 3, 5),   "wp": "WP-SECURITY", "desc": "New APRA compliance requirements - CPS 234 remediation activities",  "impact": 210_000,  "status": "Pending",   "approver": ""},
    {"id": "CR-005", "date": datetime.datetime(2026, 3, 18),  "wp": "WP-DATA",     "desc": "Team augmentation - 3 contractors for Databricks migration sprint",  "impact": 145_000,  "status": "Approved",  "approver": "Michael Chen"},
]

# Baseline line items
BASELINE_ITEMS = [
    {"source": "Internal", "stream": "Cloud Services",      "sub": "WP-CLOUD",    "phase": "Discovery", "comment": "Cloud readiness assessment",      "dnp": "Y", "budget": 320_000},
    {"source": "Internal", "stream": "Cloud Services",      "sub": "WP-CLOUD",    "phase": "Build",     "comment": "Landing zone build-out",          "dnp": "Y", "budget": 1_450_000},
    {"source": "Internal", "stream": "Cloud Services",      "sub": "WP-CLOUD",    "phase": "Migrate",   "comment": "Workload migration waves 1-4",   "dnp": "Y", "budget": 1_880_000},
    {"source": "Internal", "stream": "Cloud Services",      "sub": "WP-CLOUD",    "phase": "Operate",   "comment": "Steady-state cloud ops",          "dnp": "Y", "budget": 550_000},
    {"source": "Internal", "stream": "Data & Analytics",    "sub": "WP-DATA",     "phase": "Discovery", "comment": "Data landscape assessment",       "dnp": "Y", "budget": 280_000},
    {"source": "Internal", "stream": "Data & Analytics",    "sub": "WP-DATA",     "phase": "Build",     "comment": "Databricks platform build",       "dnp": "Y", "budget": 1_620_000},
    {"source": "Internal", "stream": "Data & Analytics",    "sub": "WP-DATA",     "phase": "Operate",   "comment": "Platform support & enhancement",  "dnp": "Y", "budget": 1_200_000},
    {"source": "Internal", "stream": "Cyber Security",      "sub": "WP-SECURITY", "phase": "Build",     "comment": "Security tooling deployment",     "dnp": "Y", "budget": 1_400_000},
    {"source": "Internal", "stream": "Cyber Security",      "sub": "WP-SECURITY", "phase": "Operate",   "comment": "SOC operations & monitoring",    "dnp": "Y", "budget": 1_400_000},
    {"source": "Internal", "stream": "Engineering",         "sub": "WP-DEVOPS",   "phase": "Build",     "comment": "CI/CD pipeline & IaC",            "dnp": "Y", "budget": 1_100_000},
    {"source": "Internal", "stream": "Engineering",         "sub": "WP-DEVOPS",   "phase": "Operate",   "comment": "DevOps BAU & automation",         "dnp": "Y", "budget": 800_000},
    {"source": "Internal", "stream": "Legacy Systems",      "sub": "WP-LEGACY",   "phase": "Discovery", "comment": "Legacy app inventory & triage",   "dnp": "Y", "budget": 240_000},
    {"source": "Internal", "stream": "Legacy Systems",      "sub": "WP-LEGACY",   "phase": "Migrate",   "comment": "Application migration & retire",  "dnp": "Y", "budget": 1_560_000},
    {"source": "Internal", "stream": "Legacy Systems",      "sub": "WP-LEGACY",   "phase": "Close",     "comment": "Decommission & disposal",         "dnp": "Y", "budget": 600_000},
    {"source": "External", "stream": "Digital",             "sub": "WP-UX",       "phase": "Build",     "comment": "Design system & web portal",      "dnp": "N", "budget": 1_000_000},
    {"source": "External", "stream": "Digital",             "sub": "WP-UX",       "phase": "Operate",   "comment": "UX maintenance & iteration",     "dnp": "N", "budget": 600_000},
    {"source": "Internal", "stream": "Infrastructure",      "sub": "WP-INFRA",    "phase": "Build",     "comment": "DC refresh & network upgrade",    "dnp": "Y", "budget": 2_200_000},
    {"source": "Internal", "stream": "Infrastructure",      "sub": "WP-INFRA",    "phase": "Operate",   "comment": "Infra BAU & patching",            "dnp": "Y", "budget": 1_300_000},
    {"source": "Internal", "stream": "Program Office",      "sub": "WP-PMO",      "phase": "Operate",   "comment": "Program governance & reporting",  "dnp": "Y", "budget": 1_200_000},
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def generate_month_dates(start_date_str: str, duration: int) -> list[datetime.datetime]:
    """Return a list of datetime objects for the 1st of each month."""
    year, month = map(int, start_date_str.split("-"))
    dates = []
    for i in range(duration):
        m = month + i
        y = year + (m - 1) // 12
        m = ((m - 1) % 12) + 1
        dates.append(datetime.datetime(y, m, 1))
    return dates


def apply_header_style(cell):
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
    cell.alignment = Alignment(horizontal="center", wrap_text=True)
    cell.border = THIN_BORDER


def set_col_width(ws, col_idx, width):
    ws.column_dimensions[get_column_letter(col_idx)].width = width


def bell_curve_spread(total: float, n_months: int, peak_center: float = 0.4,
                      spread: float = 0.25) -> list[float]:
    """Distribute total across n_months using a bell curve shape.

    peak_center: where the peak falls (0.0 = start, 1.0 = end)
    spread: width of the bell (smaller = sharper peak)
    """
    if n_months == 0:
        return []
    raw = []
    for i in range(n_months):
        x = i / max(n_months - 1, 1)
        val = math.exp(-0.5 * ((x - peak_center) / spread) ** 2)
        raw.append(val)
    total_raw = sum(raw)
    if total_raw == 0:
        return [total / n_months] * n_months
    return [round(total * v / total_raw) for v in raw]


def front_loaded_spread(total: float, n_months: int) -> list[float]:
    """Front-loaded ramp up, peak in first third, taper off."""
    return bell_curve_spread(total, n_months, peak_center=0.3, spread=0.3)


def steady_spread(total: float, n_months: int) -> list[float]:
    """Relatively even spread with slight variation."""
    if n_months == 0:
        return []
    base = total / n_months
    result = []
    random.seed(42)
    for _ in range(n_months):
        result.append(round(base * (0.9 + random.random() * 0.2)))
    # Adjust to hit the target total
    diff = total - sum(result)
    result[n_months // 2] += diff
    return result


def generate_resource_pool():
    """Generate 40 realistic resources."""
    random.seed(123)
    resources = []
    used_names = set()

    for i in range(40):
        while True:
            first = FIRST_NAMES[i % len(FIRST_NAMES)]
            last = LAST_NAMES[i % len(LAST_NAMES)]
            if (first, last) not in used_names:
                used_names.add((first, last))
                break
            last = LAST_NAMES[(i + 7) % len(LAST_NAMES)]
            used_names.add((first, last))
            break

        level_info = LEVELS[i % len(LEVELS)]
        city_info = CITIES[i % len(CITIES)]
        rate_lo, rate_hi = level_info["rate_range"]
        rate = round(random.uniform(rate_lo, rate_hi), 2)
        track = CAREER_TRACKS[i % len(CAREER_TRACKS)]

        resources.append({
            "eid": f"{first.lower()}.{last.lower()}",
            "name": f"{first} {last}",
            "level": level_info["name"],
            "rate": rate,
            "city": city_info["city"],
            "country": city_info["country"],
            "profile": city_info["profile"],
            "track": track,
            "obu": "Technology",
            "bill_code": f"BC{1000 + i:04d}",
        })

    return resources


# ---------------------------------------------------------------------------
# Sheet builders
# ---------------------------------------------------------------------------

def build_summary_sheet(wb: Workbook, month_dates: list[datetime.datetime]):
    """Build the Summary sheet with 8 work packages."""
    ws = wb.active
    ws.title = "Summary"

    # Title
    ws.merge_cells("A1:R1")
    ws["A1"] = "EAC Resource Tracker - Digital Transformation Program"
    ws["A1"].font = TITLE_FONT
    ws["A1"].alignment = Alignment(horizontal="center")

    # Row 2: subtitle
    ws.merge_cells("A2:R2")
    ws["A2"] = "FY26 - FY28 | July 2025 - June 2028 | Total ODE: $20.7M"
    ws["A2"].font = Font(size=10, italic=True, color="666666")
    ws["A2"].alignment = Alignment(horizontal="center")

    # Headers in row 3
    headers = [
        "#", "", "RU / Work Package", "Total Variance", "Actuals + Forecast",
        "Total ODE", "FY26 Variance", "FY26 Actuals", "FY26 ODE",
        "FY27 Variance", "FY27 Forecast", "FY27 ODE",
        "FY28 Variance", "FY28 Forecast", "FY28 ODE",
    ]
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=col_idx, value=header)
        apply_header_style(cell)

    set_col_width(ws, 1, 5)
    set_col_width(ws, 2, 2)
    set_col_width(ws, 3, 28)
    for c in range(4, 16):
        set_col_width(ws, c, 16)

    # Data rows
    data_start_row = 4
    for idx, wp in enumerate(WP_DEFS):
        row = data_start_row + idx
        ode = wp["total_ode"]
        eac = round(ode * wp["eac_factor"])
        variance = ode - eac

        fy_ode = [round(ode * s) for s in wp["fy_split"]]
        fy_eac = [round(ode * s * wp["eac_factor"]) for s in wp["fy_split"]]
        fy_var = [fy_ode[j] - fy_eac[j] for j in range(3)]

        ws.cell(row=row, column=1, value=idx + 1).border = THIN_BORDER
        ws.cell(row=row, column=2, value="").border = THIN_BORDER
        c3 = ws.cell(row=row, column=3, value=wp["name"])
        c3.font = Font(bold=True)
        c3.border = THIN_BORDER

        values = [variance, eac, ode] + [fy_var[0], fy_eac[0], fy_ode[0],
                                          fy_var[1], fy_eac[1], fy_ode[1],
                                          fy_var[2], fy_eac[2], fy_ode[2]]
        for col_offset, val in enumerate(values):
            cell = ws.cell(row=row, column=4 + col_offset, value=val)
            cell.number_format = MONEY_FORMAT
            cell.border = THIN_BORDER
            # Color variance cells
            if col_offset in (0, 3, 6, 9):
                if val < 0:
                    cell.font = Font(color="9C0006")
                elif val > 0:
                    cell.font = Font(color="006100")

    # TOTAL row
    total_row = data_start_row + len(WP_DEFS)
    ws.cell(row=total_row, column=1, value="").border = THIN_BORDER
    ws.cell(row=total_row, column=2, value="").border = THIN_BORDER
    tc = ws.cell(row=total_row, column=3, value="TOTAL")
    tc.font = TOTAL_FONT
    tc.fill = TOTAL_FILL
    tc.border = THIN_BORDER

    for col in range(4, 16):
        col_letter = get_column_letter(col)
        formula = f"=SUM({col_letter}{data_start_row}:{col_letter}{total_row - 1})"
        cell = ws.cell(row=total_row, column=col, value=formula)
        cell.number_format = MONEY_FORMAT
        cell.font = TOTAL_FONT
        cell.fill = TOTAL_FILL
        cell.border = THIN_BORDER

    ws.freeze_panes = "D4"


def build_baseline_sheet(wb: Workbook, month_dates: list[datetime.datetime]):
    """Build the Baseline sheet with 19 budget lines."""
    ws = wb.create_sheet("Baseline")

    ws.merge_cells("A1:G1")
    ws["A1"] = "Baseline Budget Allocation - Digital Transformation Program"
    ws["A1"].font = TITLE_FONT

    fixed_headers = [
        ("A", "Source"), ("B", "Stream"), ("C", "Sub Stream"),
        ("D", "Phase"), ("E", "Comment"), ("F", "Payroll DNP"), ("G", "Total Budget"),
    ]
    for col_letter, header in fixed_headers:
        cell = ws[f"{col_letter}2"]
        cell.value = header
        apply_header_style(cell)

    set_col_width(ws, 1, 14)
    set_col_width(ws, 2, 20)
    set_col_width(ws, 3, 18)
    set_col_width(ws, 4, 12)
    set_col_width(ws, 5, 35)
    set_col_width(ws, 6, 14)
    set_col_width(ws, 7, 16)

    for i, dt in enumerate(month_dates):
        col_idx = 8 + i
        cell = ws.cell(row=2, column=col_idx, value=dt)
        cell.number_format = "MMM-YY"
        apply_header_style(cell)
        set_col_width(ws, col_idx, 12)

    # Phase spread profiles
    phase_profiles = {
        "Discovery": {"peak": 0.15, "spread": 0.12},
        "Build":     {"peak": 0.35, "spread": 0.20},
        "Migrate":   {"peak": 0.50, "spread": 0.18},
        "Operate":   {"peak": 0.70, "spread": 0.25},
        "Close":     {"peak": 0.85, "spread": 0.15},
    }

    for row_idx, item in enumerate(BASELINE_ITEMS, start=3):
        ws.cell(row=row_idx, column=1, value=item["source"]).border = THIN_BORDER
        ws.cell(row=row_idx, column=2, value=item["stream"]).border = THIN_BORDER
        ws.cell(row=row_idx, column=3, value=item["sub"]).border = THIN_BORDER
        ws.cell(row=row_idx, column=4, value=item["phase"]).border = THIN_BORDER
        ws.cell(row=row_idx, column=5, value=item["comment"]).border = THIN_BORDER
        ws.cell(row=row_idx, column=6, value=item["dnp"]).border = THIN_BORDER

        budget_cell = ws.cell(row=row_idx, column=7, value=item["budget"])
        budget_cell.number_format = MONEY_FORMAT
        budget_cell.border = THIN_BORDER

        profile = phase_profiles.get(item["phase"], {"peak": 0.5, "spread": 0.25})
        monthly = bell_curve_spread(item["budget"], len(month_dates),
                                     peak_center=profile["peak"],
                                     spread=profile["spread"])
        for i, val in enumerate(monthly):
            cell = ws.cell(row=row_idx, column=8 + i, value=val)
            cell.number_format = MONEY_FORMAT
            cell.border = THIN_BORDER

    ws.freeze_panes = "H3"


def build_resource_roster_sheet(wb: Workbook, resources: list[dict]):
    """Build the Resource Roster with 40 people."""
    ws = wb.create_sheet("Resource Roster")

    headers = [
        "Enterprise ID", "OBU", "Type / Cost Center Career Track",
        "Economic Profile", "Level", "Bill Code",
        "Loaded Cost Rate (Hour)", "City", "LCR (Daily)",
        "Work Hour", "Country",
    ]
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        apply_header_style(cell)

    widths = [22, 14, 30, 18, 22, 14, 22, 16, 14, 12, 14]
    for col_idx, w in enumerate(widths, start=1):
        set_col_width(ws, col_idx, w)

    for row_idx, res in enumerate(resources, start=2):
        daily_rate = round(res["rate"] * 8, 2)
        cost_center = f"{res['track']} / {random.randint(1000,9999)} / MC"
        values = [
            res["eid"], res["obu"], cost_center, res["profile"],
            res["level"], res["bill_code"], res["rate"],
            res["city"], daily_rate, 8.0, res["country"],
        ]
        for col_idx, val in enumerate(values, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = THIN_BORDER
            if col_idx == 7:
                cell.number_format = MONEY_FORMAT_DECIMAL
            if col_idx == 9:
                cell.number_format = MONEY_FORMAT_DECIMAL

    ws.freeze_panes = "A2"


def build_actual_payroll_sheet(wb: Workbook, month_dates: list[datetime.datetime]):
    """Build the Actual Payroll sheet with monthly actuals for 8 WPs."""
    ws = wb.create_sheet("Actual Payroll")

    fixed_headers = ["RU", "Phase", "Security", "Timesheet Month", "WBS", "WMU Name"]
    for col_idx, header in enumerate(fixed_headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        apply_header_style(cell)

    widths = [16, 10, 10, 16, 14, 22]
    for col_idx, w in enumerate(widths, start=1):
        set_col_width(ws, col_idx, w)

    for i, dt in enumerate(month_dates):
        col_idx = 7 + i
        cell = ws.cell(row=1, column=col_idx, value=dt)
        cell.number_format = "MMM-YY"
        apply_header_style(cell)
        set_col_width(ws, col_idx, 12)

    # "Current" month index: April 2026 = month index 9 (Jul 2025 = 0)
    current_month_idx = 9  # Apr 2026

    wp_actuals_config = {
        "WP-CLOUD":    {"base": 140_000, "variance": 1.06, "phase": "Migrate",   "wbs": "WBS-CLOUD-001",  "wmu": "Cloud Services"},
        "WP-DATA":     {"base": 95_000,  "variance": 1.00, "phase": "Build",     "wbs": "WBS-DATA-001",   "wmu": "Data & Analytics"},
        "WP-SECURITY": {"base": 85_000,  "variance": 0.92, "phase": "Build",     "wbs": "WBS-SEC-001",    "wmu": "Cyber Security"},
        "WP-DEVOPS":   {"base": 55_000,  "variance": 1.02, "phase": "Build",     "wbs": "WBS-DEV-001",    "wmu": "Engineering"},
        "WP-LEGACY":   {"base": 65_000,  "variance": 1.15, "phase": "Discovery", "wbs": "WBS-LEG-001",    "wmu": "Legacy Systems"},
        "WP-UX":       {"base": 50_000,  "variance": 0.88, "phase": "Build",     "wbs": "WBS-UX-001",     "wmu": "Digital"},
        "WP-INFRA":    {"base": 115_000, "variance": 1.07, "phase": "Build",     "wbs": "WBS-INFRA-001",  "wmu": "Infrastructure"},
        "WP-PMO":      {"base": 35_000,  "variance": 1.00, "phase": "Operate",   "wbs": "WBS-PMO-001",    "wmu": "Program Office"},
    }

    random.seed(77)
    for row_idx, wp in enumerate(WP_DEFS, start=2):
        config = wp_actuals_config[wp["id"]]
        ws.cell(row=row_idx, column=1, value=wp["id"]).border = THIN_BORDER
        ws.cell(row=row_idx, column=2, value=config["phase"]).border = THIN_BORDER
        ws.cell(row=row_idx, column=3, value="N").border = THIN_BORDER
        ws.cell(row=row_idx, column=4, value="2025-07").border = THIN_BORDER
        ws.cell(row=row_idx, column=5, value=config["wbs"]).border = THIN_BORDER
        ws.cell(row=row_idx, column=6, value=config["wmu"]).border = THIN_BORDER

        for i in range(len(month_dates)):
            if i <= current_month_idx:
                # Ramp up over first few months
                ramp = min(1.0, 0.5 + i * 0.1) if i < 6 else 1.0
                noise = 0.9 + random.random() * 0.2
                val = round(config["base"] * config["variance"] * ramp * noise)
            else:
                val = 0
            cell = ws.cell(row=row_idx, column=7 + i, value=val)
            cell.number_format = MONEY_FORMAT
            cell.border = THIN_BORDER

    ws.freeze_panes = "G2"


def build_approved_changes_sheet(wb: Workbook):
    """Build the Approved Changes sheet with 5 CRs."""
    ws = wb.create_sheet("Approved Changes")

    headers = ["Change #", "Date", "RU", "Description", "Impact ($)", "Status", "Approved By"]
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        apply_header_style(cell)

    widths = [12, 14, 16, 55, 14, 12, 20]
    for col_idx, w in enumerate(widths, start=1):
        set_col_width(ws, col_idx, w)

    for row_idx, cr in enumerate(CHANGE_REQUESTS, start=2):
        ws.cell(row=row_idx, column=1, value=cr["id"]).border = THIN_BORDER
        date_cell = ws.cell(row=row_idx, column=2, value=cr["date"])
        date_cell.number_format = "YYYY-MM-DD"
        date_cell.border = THIN_BORDER
        ws.cell(row=row_idx, column=3, value=cr["wp"]).border = THIN_BORDER
        ws.cell(row=row_idx, column=4, value=cr["desc"]).border = THIN_BORDER
        impact_cell = ws.cell(row=row_idx, column=5, value=cr["impact"])
        impact_cell.number_format = MONEY_FORMAT
        impact_cell.border = THIN_BORDER
        if cr["impact"] < 0:
            impact_cell.font = Font(color="006100")

        status_cell = ws.cell(row=row_idx, column=6, value=cr["status"])
        status_cell.border = THIN_BORDER
        if cr["status"] == "Pending":
            status_cell.font = Font(color="FF8C00", bold=True)

        ws.cell(row=row_idx, column=7, value=cr["approver"]).border = THIN_BORDER

    ws.freeze_panes = "A2"


def build_wp_sheet(wb: Workbook, wp: dict, month_dates: list[datetime.datetime],
                   resources: list[dict], resource_counter: list[int]):
    """Build a single WP detail sheet."""
    ws = wb.create_sheet(wp["id"])
    month_start_col = 8  # Column H

    # Row 1: Monthly date headers
    for i, dt in enumerate(month_dates):
        col_idx = month_start_col + i
        cell = ws.cell(row=1, column=col_idx, value=dt)
        cell.number_format = "MMM-YY"
        apply_header_style(cell)
        set_col_width(ws, col_idx, 12)

    col_widths = [22, 22, 22, 22, 12, 14, 14]
    for ci, w in enumerate(col_widths, start=1):
        set_col_width(ws, ci, w)

    # Rows 2-3: Metadata
    ws.cell(row=2, column=1, value="Workstream").font = LABEL_FONT
    ws.cell(row=2, column=2, value=wp["name"])
    ws.cell(row=3, column=1, value="Team Name").font = LABEL_FONT
    ws.cell(row=3, column=2, value=f"Team {wp['id']}")

    # Row 5: Overall
    ws.cell(row=5, column=1, value="Overall").font = SUBTITLE_FONT

    # Row 6: Overall Baseline -- bell curve distribution
    ws.cell(row=6, column=1, value="Overall Baseline").font = LABEL_FONT
    ode = wp["total_ode"]
    baseline_monthly = bell_curve_spread(ode, len(month_dates),
                                          peak_center=0.35, spread=0.28)
    for i, val in enumerate(baseline_monthly):
        cell = ws.cell(row=6, column=month_start_col + i, value=val)
        cell.number_format = MONEY_FORMAT
        cell.border = THIN_BORDER

    # Row 7: EAC -- actuals for past months, forecast for future
    ws.cell(row=7, column=1, value="EAC").font = LABEL_FONT
    eac_total = round(ode * wp["eac_factor"])
    eac_monthly = bell_curve_spread(eac_total, len(month_dates),
                                     peak_center=0.35, spread=0.28)
    current_month_idx = 9  # Apr 2026
    random.seed(hash(wp["id"]) & 0xFFFFFFFF)
    for i, val in enumerate(eac_monthly):
        if i <= current_month_idx:
            # Add some noise to actuals
            noise = 0.92 + random.random() * 0.16
            val = round(val * noise)
        cell = ws.cell(row=7, column=month_start_col + i, value=val)
        cell.number_format = MONEY_FORMAT
        cell.border = THIN_BORDER

    # Row 8: Variance formula
    ws.cell(row=8, column=1, value="Variance").font = LABEL_FONT
    for i in range(len(month_dates)):
        col_letter = get_column_letter(month_start_col + i)
        cell = ws.cell(row=8, column=month_start_col + i, value=f"={col_letter}6-{col_letter}7")
        cell.number_format = MONEY_FORMAT
        cell.border = THIN_BORDER

    # Row 15: Resource header
    resource_header_row = 15
    res_headers = ["Enterprise ID", "Person Name", "Role", "Level", "Phase", "Country", "LCR (AUD)"]
    for ci, h in enumerate(res_headers, start=1):
        cell = ws.cell(row=resource_header_row, column=ci, value=h)
        apply_header_style(cell)

    for i, dt in enumerate(month_dates):
        col_idx = month_start_col + i
        cell = ws.cell(row=resource_header_row, column=col_idx, value=dt)
        cell.number_format = "MMM-YY"
        apply_header_style(cell)

    # Resources
    wp_roles = WP_ROLES[wp["id"]]
    for r_idx, role_def in enumerate(wp_roles):
        row = resource_header_row + 1 + r_idx
        res = resources[resource_counter[0] % len(resources)]
        resource_counter[0] += 1

        level = LEVELS[role_def["level_idx"]]
        city = CITIES[role_def["city_idx"]]
        rate_lo, rate_hi = level["rate_range"]
        random.seed(hash(role_def["role"]) & 0xFFFFFFFF)
        rate = round(random.uniform(rate_lo, rate_hi), 2)

        eid = f"{res['name'].split()[0].lower()}.{res['name'].split()[1].lower()}"

        ws.cell(row=row, column=1, value=eid).border = THIN_BORDER
        ws.cell(row=row, column=2, value=res["name"]).border = THIN_BORDER
        ws.cell(row=row, column=3, value=role_def["role"]).border = THIN_BORDER
        ws.cell(row=row, column=4, value=level["name"]).border = THIN_BORDER
        # Determine phase from position in timeline
        progress = role_def["start"] / len(month_dates)
        if progress < 0.15:
            phase = "Discovery"
        elif progress < 0.5:
            phase = "Build"
        else:
            phase = "Operate"
        ws.cell(row=row, column=5, value=phase).border = THIN_BORDER
        ws.cell(row=row, column=6, value=city["country"]).border = THIN_BORDER
        lcr_cell = ws.cell(row=row, column=7, value=rate)
        lcr_cell.number_format = MONEY_FORMAT_DECIMAL
        lcr_cell.border = THIN_BORDER

        # Monthly hours
        start_m = role_def["start"]
        end_m = min(role_def["end"], len(month_dates))
        base_hours = 152 if role_def["hours_type"] == "full" else random.randint(40, 80)

        for i in range(len(month_dates)):
            if i < start_m or i >= end_m:
                hours = 0
            else:
                active_months = end_m - start_m
                pos_in_range = (i - start_m) / max(active_months - 1, 1)
                # Ramp up first 2 months, ramp down last 2
                if i - start_m < 2:
                    ramp = 0.5 + 0.25 * (i - start_m)
                elif end_m - i <= 2:
                    ramp = 0.5 + 0.25 * (end_m - i - 1)
                else:
                    ramp = 1.0
                noise = 0.9 + random.random() * 0.2
                hours = round(base_hours * ramp * noise)
                # Future months past current: keep the forecast value but no noise
                if i > 9:
                    hours = round(base_hours * ramp)

            cell = ws.cell(row=row, column=month_start_col + i, value=hours)
            cell.number_format = HOURS_FORMAT
            cell.border = THIN_BORDER

    ws.freeze_panes = f"H{resource_header_row + 1}"


def build_how_to_customize_sheet(wb: Workbook):
    """Build the How to Customize instruction sheet."""
    ws = wb.create_sheet("How to Customize")

    set_col_width(ws, 1, 5)
    set_col_width(ws, 2, 90)

    row = 1

    def add_section(title: str):
        nonlocal row
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
        cell = ws.cell(row=row, column=1, value=title)
        cell.font = SECTION_FONT
        cell.fill = SECTION_FILL
        cell.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[row].height = 30
        row += 1

    def add_instruction(step: str, text: str, fill=None):
        nonlocal row
        step_cell = ws.cell(row=row, column=1, value=step)
        step_cell.font = STEP_FONT
        step_cell.alignment = Alignment(horizontal="center", vertical="top")
        text_cell = ws.cell(row=row, column=2, value=text)
        text_cell.font = BODY_FONT
        text_cell.alignment = WRAP_ALIGN
        if fill:
            step_cell.fill = fill
            text_cell.fill = fill
        ws.row_dimensions[row].height = 25
        row += 1

    def add_body(text: str, fill=None, bold=False):
        nonlocal row
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
        cell = ws.cell(row=row, column=1, value=text)
        cell.font = Font(size=10, bold=bold)
        cell.alignment = WRAP_ALIGN
        if fill:
            cell.fill = fill
        ws.row_dimensions[row].height = 25
        row += 1

    def add_blank():
        nonlocal row
        ws.row_dimensions[row].height = 10
        row += 1

    # ---- Getting Started ----
    add_section("Getting Started")
    add_body("This workbook contains sample data for a fictional Digital Transformation Program.", TIP_FILL)
    add_body("Follow the steps below to replace it with your own project data.", TIP_FILL)
    add_body("Each step is clearly marked so you can work through them in order.", TIP_FILL)
    add_blank()

    # ---- Step 1 ----
    add_section("Step 1: Define Your Work Packages")
    add_instruction("1a", "Delete the sample WP sheets (WP-CLOUD through WP-PMO) by right-clicking each tab and selecting 'Delete'.", DO_FILL)
    add_instruction("1b", "Create new sheets for your work packages. You can copy an existing WP sheet as a starting template.", DO_FILL)
    add_instruction("1c", "Name each sheet tab to match your WP identifier (e.g., WP-NETWORK, WP-APP, etc.).", DO_FILL)
    add_instruction("1d", "Keep the same row structure: Row 1 = dates, Row 6 = Baseline, Row 7 = EAC, Row 8 = Variance, Row 15 = Resource headers.", DO_FILL)
    add_blank()

    # ---- Step 2 ----
    add_section("Step 2: Update the Summary Sheet")
    add_instruction("2a", "Replace sample WP names in Column C with your actual work package names.", DO_FILL)
    add_instruction("2b", "Add or remove rows as needed. Keep the TOTAL row at the bottom with SUM formulas.", DO_FILL)
    add_instruction("2c", "Update FY labels in the header row if your fiscal year differs (e.g., FY25 instead of FY26).", DO_FILL)
    add_instruction("2d", "Variance values should be ODE minus EAC. Positive = under budget, negative = over budget.", TIP_FILL)
    add_blank()

    # ---- Step 3 ----
    add_section("Step 3: Set Up Your Resource Roster")
    add_instruction("3a", "Delete all sample resources from the Resource Roster sheet.", DO_FILL)
    add_instruction("3b", "Add your team members with their Enterprise IDs in the format: first.last", DO_FILL)
    add_instruction("3c", "Set the correct hourly rate (Loaded Cost Rate) and level for each person.", DO_FILL)
    add_instruction("3d", "Enterprise IDs MUST match exactly across all sheets. This is how the tracker links people to work packages.", DO_FILL)
    add_blank()

    # ---- Step 4 ----
    add_section("Step 4: Fill In Each Work Package Sheet")
    add_instruction("4a", "Copy the structure from a sample WP sheet if you need a starting template.", DO_FILL)
    add_instruction("4b", "Row 1: Keep the monthly date columns exactly as they are. Do not change dates.", DO_FILL)
    add_instruction("4c", "Row 6 (Overall Baseline): Enter your approved monthly budget in DOLLARS.", DO_FILL)
    add_instruction("4d", "Row 7 (EAC): Enter actual spend for past months and forecast for future months, in DOLLARS.", DO_FILL)
    add_instruction("4e", "Row 16+: Add resources with monthly HOURS (not dollars). The tracker multiplies hours by LCR automatically.", DO_FILL)
    add_blank()

    # ---- Step 5 ----
    add_section("Step 5: Update Baseline & Payroll Sheets")
    add_instruction("5a", "Baseline sheet: Enter your approved budget breakdown by stream, phase, and month.", DO_FILL)
    add_instruction("5b", "Actual Payroll sheet: Enter your actual monthly charges by work package.", DO_FILL)
    add_instruction("5c", "Approved Changes: Log any change requests with their dollar impact and status.", DO_FILL)
    add_blank()

    # ---- Step 6 ----
    add_section("Step 6: Upload to the App")
    add_instruction("6a", "Save the file as .xlsx format (not .xls or .csv).", DO_FILL)
    add_instruction("6b", "Open the Resource & Cost Tracker app in your browser.", DO_FILL)
    add_instruction("6c", "Click 'Upload New File' on the Dashboard page.", DO_FILL)
    add_instruction("6d", "Select your file and wait for the import to complete.", DO_FILL)
    add_blank()

    # ---- What NOT to Change ----
    add_section("What NOT to Change")
    add_instruction("X", "Do NOT rename these sheets: Summary, Baseline, Resource Roster, Actual Payroll, Approved Changes.", DONT_FILL)
    add_instruction("X", "Do NOT change the date format in Row 1 of WP sheets. Dates must remain as Excel datetime values, not text strings.", DONT_FILL)
    add_instruction("X", "Do NOT mix hours and dollars. WP resource rows (Row 16+) must be in HOURS. Everything else (Baseline, EAC, Payroll) is in DOLLARS.", DONT_FILL)
    add_instruction("X", "Do NOT delete Row 15 (the resource header row) from WP sheets. The tracker uses it to identify resource columns.", DONT_FILL)
    add_instruction("X", "Do NOT change column positions. The tracker expects 'Enterprise ID' in column A of the resource section.", DONT_FILL)
    add_blank()

    # ---- Tips & Tricks ----
    add_section("Tips & Tricks")
    add_body("Use formulas in the Summary sheet to pull totals from WP sheets. For example: =SUM('WP-CLOUD'!H6:AQ6)", TIP_FILL)
    add_body("Variance = Baseline - EAC. Positive means under budget (good). Negative means over budget (needs attention).", TIP_FILL)
    add_body("You can add phase labels (Discovery, Build, Migrate, Operate, Close) in the Phase column of resource rows.", TIP_FILL)
    add_body("Resources can appear on multiple WP sheets. Use the same Enterprise ID to track someone across work packages.", TIP_FILL)
    add_body("For part-time resources, enter reduced hours (e.g., 40-80 hrs/month instead of 150+).", TIP_FILL)
    add_body("The tracker auto-calculates cost = hours * hourly rate (LCR). You never need to enter dollar amounts in resource rows.", TIP_FILL)
    add_body("Back up your file before uploading. The app reads the file but does not modify it.", TIP_FILL)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def generate_workbook(output_path: str = "sample_project.xlsx"):
    """Generate the complete sample workbook."""
    wb = Workbook()
    month_dates = generate_month_dates(START_DATE, DURATION_MONTHS)
    resources = generate_resource_pool()

    print(f"Generating sample workbook: {output_path}")
    print(f"  Project:    Digital Transformation Program")
    print(f"  Duration:   {DURATION_MONTHS} months ({month_dates[0].strftime('%b %Y')} - {month_dates[-1].strftime('%b %Y')})")
    print(f"  Work Pkgs:  {len(WP_DEFS)}")
    print(f"  Resources:  {len(resources)}")
    print(f"  Total ODE:  ${sum(wp['total_ode'] for wp in WP_DEFS):,.0f}")
    print()

    print("  [1/14] Summary sheet...")
    build_summary_sheet(wb, month_dates)

    print("  [2/14] Baseline sheet...")
    build_baseline_sheet(wb, month_dates)

    print("  [3/14] Resource Roster sheet (40 resources)...")
    build_resource_roster_sheet(wb, resources)

    print("  [4/14] Actual Payroll sheet...")
    build_actual_payroll_sheet(wb, month_dates)

    print("  [5/14] Approved Changes sheet (5 CRs)...")
    build_approved_changes_sheet(wb)

    resource_counter = [0]
    for idx, wp in enumerate(WP_DEFS):
        step = 6 + idx
        n_res = len(WP_ROLES[wp["id"]])
        print(f"  [{step}/14] {wp['id']} sheet ({wp['name']}, {n_res} resources)...")
        build_wp_sheet(wb, wp, month_dates, resources, resource_counter)

    print("  [14/14] How to Customize sheet...")
    build_how_to_customize_sheet(wb)

    wb.save(output_path)
    print()
    print(f"Sample workbook saved to: {output_path}")
    print()
    print("  Sheets created:")
    for sheet_name in wb.sheetnames:
        print(f"    - {sheet_name}")
    print()
    print("  Open the file in Excel to explore the sample data,")
    print("  or upload it directly to the Resource & Cost Tracker app.")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a realistic sample Excel workbook for the Resource & Cost Tracker.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
This generates a complete workbook with realistic data for a fictional
"Digital Transformation Program" spanning FY26-FY28 (~$20.7M).

Examples:
  python generate_sample.py
  python generate_sample.py --output my_sample.xlsx
        """,
    )
    parser.add_argument(
        "--output",
        default="sample_project.xlsx",
        help="Output file path (default: sample_project.xlsx)",
    )

    args = parser.parse_args()
    generate_workbook(output_path=args.output)


if __name__ == "__main__":
    main()
