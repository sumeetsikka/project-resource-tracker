"""
Generates a blank Excel template for the Project Resource & Forecast Tracker.

Output: Project_Resource_Tracker_Template.xlsx with:
  - Instructions tab (first, yellow)
  - Summary, Baseline, Resource Roster, Actual Payroll, Approved Changes
  - 5 sample RU tabs (RU001 ... RU005) with header block + resources block + monthly summary
  - Data validation drop-downs for Level, Status, Phase, Country
  - Instruction blocks on every tab
  - Sample row(s) on every tab so teams can see the expected format

Run:  python generate_template.py
"""

from datetime import date
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

# ---------------------------------------------------------------------------
# CONFIG — change these to retarget the template
# ---------------------------------------------------------------------------
NUM_RU_TABS = 5
START_FY_YEAR = 2024
NUM_FYS = 4  # FY24, FY25, FY26, FY27 — Apr-Mar fiscal year
RU_NAMES = [
    ("RU001", "Platform Modernization"),
    ("RU002", "Security Hardening"),
    ("RU003", "Cloud Migration"),
    ("RU004", "Data Pipeline"),
    ("RU005", "DevOps Transformation"),
]

LEVELS = [
    "4-MD",
    "5-Associate Director",
    "6-Senior Manager",
    "7-Manager",
    "8-Associate Manager/Senior Consultant",
    "9-Team Lead/Consultant",
    "10-Senior Analyst",
    "11-Analyst",
    "12-Associate",
    "Subcontractor",
]
STATUSES = ["Active", "Rolling Off", "Vacancy", "TBD"]
PHASES = ["Build", "Run", "Plan", "Stabilize"]
COUNTRIES = ["AU", "IN", "PH", "US", "UK", "CA", "Other"]

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
HEADER_FILL = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
INSTR_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
INSTR_FONT = Font(name="Calibri", size=10, italic=True, color="78350F")
SAMPLE_FILL = PatternFill(start_color="ECFDF5", end_color="ECFDF5", fill_type="solid")
SAMPLE_FONT = Font(name="Calibri", size=10, italic=True, color="065F46")
TITLE_FONT = Font(name="Calibri", size=16, bold=True, color="1E3A8A")
SECTION_FONT = Font(name="Calibri", size=12, bold=True, color="1E3A8A")
THIN = Side(border_style="thin", color="CBD5E1")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def fy_months(start_year: int, num_fys: int) -> list[str]:
    """Generate YYYY-MM month strings spanning N fiscal years (Apr–Mar)."""
    months = []
    for i in range(num_fys):
        year = start_year + i
        for m in range(4, 13):  # Apr-Dec
            months.append(f"{year}-{m:02d}")
        for m in range(1, 4):  # Jan-Mar of next year
            months.append(f"{year+1}-{m:02d}")
    return months


MONTHS = fy_months(START_FY_YEAR, NUM_FYS)


# ---------------------------------------------------------------------------
# Sheet builders
# ---------------------------------------------------------------------------
def style_header_row(ws, row_num: int, num_cols: int):
    for col in range(1, num_cols + 1):
        c = ws.cell(row=row_num, column=col)
        c.fill = HEADER_FILL
        c.font = HEADER_FONT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER
    ws.row_dimensions[row_num].height = 28


def write_instruction_block(ws, lines: list[str], start_row: int = 1, span_cols: int = 8):
    """Write a yellow instruction block at the top of a sheet."""
    ws.cell(row=start_row, column=1, value="📋 HOW TO POPULATE THIS TAB").font = Font(
        name="Calibri", size=12, bold=True, color="78350F"
    )
    ws.cell(row=start_row, column=1).fill = INSTR_FILL
    ws.merge_cells(start_row=start_row, start_column=1, end_row=start_row, end_column=span_cols)

    for i, line in enumerate(lines, start=1):
        r = start_row + i
        c = ws.cell(row=r, column=1, value=line)
        c.font = INSTR_FONT
        c.fill = INSTR_FILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=span_cols)
        ws.row_dimensions[r].height = 18

    return start_row + len(lines) + 2  # next free row, with 1 blank row gap


# ---------- Instructions tab ----------
def build_instructions(wb):
    ws = wb.create_sheet("Instructions", 0)
    ws.sheet_properties.tabColor = "F59E0B"

    ws["A1"] = "Project Resource & Forecast Tracker — Workbook Template"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:H1")
    ws.row_dimensions[1].height = 28

    intro = [
        "",
        "This template is the input format for the Project Resource & Forecast Tracker app.",
        "Fill in every tab below with your project's data, save the file, and upload it via the dashboard.",
        "",
        "📌 TAB-BY-TAB GUIDE",
        "",
    ]
    tabs = [
        ("Summary", "One row per RU. Last row must be 'Total'. FY-level rollups."),
        ("Baseline", "Month-by-month baseline budget (the originally-approved plan) per RU."),
        ("Resource Roster", "Master list of every person on the project (active, rolling off, vacancies, TBDs)."),
        ("Actual Payroll", "Actual hours and cost recorded against each resource per month."),
        ("Approved Changes", "Log of approved change requests with cost impact."),
        ("RU001 ... RU00N", "One sheet per RU. Header info + resource list + monthly Baseline/EAC/Actuals."),
    ]
    rules = [
        "",
        "⚠️ RULES & CONVENTIONS",
        "",
        "• Sheet names matter. Do not rename Summary / Baseline / Resource Roster / Actual Payroll / Approved Changes.",
        "• Month columns use YYYY-MM format (e.g. 2026-04 for April 2026). Do NOT use date types.",
        "• Currency is raw numbers, no $ symbol. Hours are raw numbers.",
        "• LCR = Loaded Cost Rate ($/hr fully loaded — billable rate to project).",
        "• Levels must be one of the 10 values in the drop-down (4-MD ... 12-Associate, Subcontractor).",
        "• Status drop-down: Active / Rolling Off / Vacancy / TBD.",
        "• Phase drop-down: Build / Run / Plan / Stabilize.",
        "• Vacancies/TBDs whose Start Date is before today's month will be discarded by the app.",
        "• You can add as many RU tabs as you need (RU006, RU007, ...) — register them in your config.py.",
        "• Cells with a green tint show example data — overwrite or delete before uploading.",
        "",
        "🎨 COLOUR KEY",
        "",
        "  Yellow band  → instructions on each tab",
        "  Blue header  → required column",
        "  Green tint   → sample row to overwrite",
        "",
        f"Template generated: {date.today().isoformat()}",
        f"Fiscal years: FY{START_FY_YEAR % 100} – FY{(START_FY_YEAR + NUM_FYS) % 100}  ({NUM_FYS} years, {len(MONTHS)} months)",
    ]

    row = 3
    for line in intro + rules:
        c = ws.cell(row=row, column=1, value=line)
        if line.startswith("📌") or line.startswith("⚠️") or line.startswith("🎨"):
            c.font = SECTION_FONT
        else:
            c.font = Font(name="Calibri", size=11)
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
        row += 1

    # Tabs table
    ws.cell(row=row, column=1, value="Tab name").font = HEADER_FONT
    ws.cell(row=row, column=1).fill = HEADER_FILL
    ws.cell(row=row, column=2, value="What goes here").font = HEADER_FONT
    ws.cell(row=row, column=2).fill = HEADER_FILL
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=8)
    style_header_row(ws, row, 8)
    row += 1
    for tab, desc in tabs:
        ws.cell(row=row, column=1, value=tab).font = Font(bold=True)
        ws.cell(row=row, column=2, value=desc)
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=8)
        row += 1

    # Column widths
    ws.column_dimensions["A"].width = 22
    for col in "BCDEFGH":
        ws.column_dimensions[col].width = 18


# ---------- Summary ----------
def build_summary(wb):
    ws = wb.create_sheet("Summary")
    ws.sheet_properties.tabColor = "3B82F6"

    instr = [
        "One row per RU. Use the same RU IDs you use in your per-RU tabs.",
        "After the last RU row, add a final row with RU ID = 'Total' that sums everything above.",
        "All currency values are raw numbers (no $ symbol).",
        "FY columns repeat 3 times: Variance, Actuals/Forecast, Budget — for each fiscal year.",
    ]
    next_row = write_instruction_block(ws, instr, span_cols=18)

    headers = ["RU ID", "Total Variance", "Actuals+Forecast", "Total Budget"]
    for i in range(NUM_FYS):
        fy_label = f"FY{(START_FY_YEAR + i) % 100:02d}"
        headers += [f"{fy_label} Variance", f"{fy_label} Actuals/Fcst", f"{fy_label} Budget"]

    for col, h in enumerate(headers, start=1):
        ws.cell(row=next_row, column=col, value=h)
    style_header_row(ws, next_row, len(headers))

    # Sample rows (5 RUs + Total) with green tint
    sample_data = [
        ["RU001", -250000, 5250000, 5000000, -50000, 1050000, 1000000, -200000, 4200000, 4000000, 0, 0, 0, 0, 0, 0],
        ["RU002", 100000, 2900000, 3000000, 50000, 950000, 1000000, 50000, 1950000, 2000000, 0, 0, 0, 0, 0, 0],
        ["RU003", -500000, 8500000, 8000000, 0, 2000000, 2000000, -500000, 6500000, 6000000, 0, 0, 0, 0, 0, 0],
        ["RU004", 150000, 3850000, 4000000, 100000, 900000, 1000000, 50000, 2950000, 3000000, 0, 0, 0, 0, 0, 0],
        ["RU005", -75000, 6075000, 6000000, -25000, 1525000, 1500000, -50000, 4550000, 4500000, 0, 0, 0, 0, 0, 0],
        ["Total", -575000, 26575000, 26000000, 75000, 6425000, 6500000, -650000, 20150000, 19500000, 0, 0, 0, 0, 0, 0],
    ]
    for r_off, row_data in enumerate(sample_data):
        for c_off, v in enumerate(row_data):
            cell = ws.cell(row=next_row + 1 + r_off, column=1 + c_off, value=v)
            cell.fill = SAMPLE_FILL
            cell.font = SAMPLE_FONT
            if c_off > 0:
                cell.number_format = '#,##0;[Red]-#,##0'

    for col in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col)].width = 16
    ws.column_dimensions["A"].width = 18


# ---------- Baseline ----------
def build_baseline(wb):
    ws = wb.create_sheet("Baseline")
    ws.sheet_properties.tabColor = "8B5CF6"

    instr = [
        "Month-by-month BASELINE budget per RU (the originally-approved monthly plan).",
        "Each RU gets one row. Columns are months in YYYY-MM format spanning all your fiscal years.",
        "Values are full-month budget in $ (no $ symbol). Leave 0 for months with no planned spend.",
    ]
    next_row = write_instruction_block(ws, instr, span_cols=min(len(MONTHS) + 2, 26))

    headers = ["RU ID"] + MONTHS
    for col, h in enumerate(headers, start=1):
        ws.cell(row=next_row, column=col, value=h)
    style_header_row(ws, next_row, len(headers))

    # Sample: 5 RUs with placeholder monthly values
    for i, (ru_id, _) in enumerate(RU_NAMES):
        r = next_row + 1 + i
        ws.cell(row=r, column=1, value=ru_id).fill = SAMPLE_FILL
        ws.cell(row=r, column=1).font = SAMPLE_FONT
        for j, _m in enumerate(MONTHS):
            cell = ws.cell(row=r, column=2 + j, value=80000 + i * 5000)
            cell.fill = SAMPLE_FILL
            cell.font = SAMPLE_FONT
            cell.number_format = '#,##0'

    ws.column_dimensions["A"].width = 14
    for col in range(2, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col)].width = 12

    ws.freeze_panes = ws.cell(row=next_row + 1, column=2)


# ---------- Resource Roster ----------
def build_roster(wb):
    ws = wb.create_sheet("Resource Roster")
    ws.sheet_properties.tabColor = "10B981"

    instr = [
        "Master list of every person on the project — active staff, vacancies, TBDs, subcontractors.",
        "Enterprise ID is unique. Use 'TBD-001', 'TBD-002', etc. for unfilled positions.",
        "Level: pick from drop-down (4-MD = most senior, 12-Associate = most junior).",
        "Status: Active = working now, Rolling Off = leaving soon, Vacancy = open req, TBD = future hire.",
        "LCR = Loaded Cost Rate ($/hr fully loaded). Country: AU, IN, PH, US, UK, CA, Other.",
        "Start/End Date: YYYY-MM-DD format. Leave End Date blank if ongoing.",
    ]
    next_row = write_instruction_block(ws, instr, span_cols=9)

    headers = ["Enterprise ID", "Name", "Role", "Level", "Country", "LCR ($/hr)", "Status", "Start Date", "End Date"]
    for col, h in enumerate(headers, start=1):
        ws.cell(row=next_row, column=col, value=h)
    style_header_row(ws, next_row, len(headers))

    sample_rows = [
        ["EID00001", "Jordan Smith",   "Tech Lead",          "7-Manager",                        "AU", 220.00, "Active",      "2024-04-01", ""],
        ["EID00002", "Priya Patel",    "Senior Developer",   "9-Team Lead/Consultant",           "IN",  85.00, "Active",      "2024-05-15", ""],
        ["EID00003", "Alex Chen",      "Solution Architect", "6-Senior Manager",                 "AU", 280.00, "Rolling Off", "2024-04-01", "2026-06-30"],
        ["EID00004", "Sam Reilly",     "Analyst",            "11-Analyst",                       "PH",  45.00, "Active",      "2025-01-10", ""],
        ["TBD-001",  "TBD",            "DevOps Engineer",    "9-Team Lead/Consultant",           "IN",  95.00, "Vacancy",     "2026-06-01", ""],
        ["TBD-002",  "TBD",            "Cloud Engineer",     "8-Associate Manager/Senior Consultant", "AU", 180.00, "TBD",      "2026-09-01", ""],
        ["SUB00001", "Acme Contractor","Specialist",          "Subcontractor",                   "AU", 250.00, "Active",      "2025-04-01", "2027-03-31"],
    ]
    for r_off, row_data in enumerate(sample_rows):
        for c_off, v in enumerate(row_data):
            cell = ws.cell(row=next_row + 1 + r_off, column=1 + c_off, value=v)
            cell.fill = SAMPLE_FILL
            cell.font = SAMPLE_FONT
            if c_off == 5:
                cell.number_format = '"$"#,##0.00'

    # Drop-downs (apply to first 1000 rows below header)
    first_data_row = next_row + 1
    last_data_row = first_data_row + 1000

    dv_level = DataValidation(
        type="list",
        formula1='"' + ",".join(LEVELS) + '"',
        allow_blank=False,
        showErrorMessage=True,
        errorTitle="Invalid Level",
        error="Pick a value from the drop-down.",
    )
    dv_level.add(f"D{first_data_row}:D{last_data_row}")
    ws.add_data_validation(dv_level)

    dv_status = DataValidation(
        type="list",
        formula1='"' + ",".join(STATUSES) + '"',
        allow_blank=False,
        showErrorMessage=True,
        errorTitle="Invalid Status",
        error="Pick: Active, Rolling Off, Vacancy, or TBD.",
    )
    dv_status.add(f"G{first_data_row}:G{last_data_row}")
    ws.add_data_validation(dv_status)

    dv_country = DataValidation(
        type="list",
        formula1='"' + ",".join(COUNTRIES) + '"',
        allow_blank=True,
    )
    dv_country.add(f"E{first_data_row}:E{last_data_row}")
    ws.add_data_validation(dv_country)

    widths = [16, 22, 24, 36, 10, 13, 14, 13, 13]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws.freeze_panes = ws.cell(row=first_data_row, column=1)


# ---------- Actual Payroll ----------
def build_payroll(wb):
    ws = wb.create_sheet("Actual Payroll")
    ws.sheet_properties.tabColor = "EF4444"

    instr = [
        "Actual hours and actual cost recorded against each resource per month.",
        "One row per (RU, Phase, Resource). Months are paired columns: '<YYYY-MM>' = hours, '<YYYY-MM>_cost' = cost in $.",
        "Phase: Build / Run / Plan / Stabilize (drop-down).",
        "Leave a month's hours/cost as 0 if the resource didn't charge that month.",
    ]

    # Build header dynamically: RU ID, Phase, Enterprise ID, then for each month two columns (hours, cost)
    headers = ["RU ID", "Phase", "Enterprise ID"]
    for m in MONTHS:
        headers += [m, f"{m}_cost"]

    next_row = write_instruction_block(ws, instr, span_cols=min(len(headers), 26))

    for col, h in enumerate(headers, start=1):
        ws.cell(row=next_row, column=col, value=h)
    style_header_row(ws, next_row, len(headers))

    # Sample row (truncated values)
    sample = ["RU001", "Build", "EID00001"]
    for _ in MONTHS:
        sample += [160, 35200]  # 160 hrs × $220 example
    for c_off, v in enumerate(sample):
        cell = ws.cell(row=next_row + 1, column=1 + c_off, value=v)
        cell.fill = SAMPLE_FILL
        cell.font = SAMPLE_FONT
        if c_off >= 3 and c_off % 2 == 0:  # cost columns
            cell.number_format = '#,##0'

    # Phase drop-down
    first_data_row = next_row + 1
    dv_phase = DataValidation(
        type="list",
        formula1='"' + ",".join(PHASES) + '"',
        allow_blank=True,
    )
    dv_phase.add(f"B{first_data_row}:B{first_data_row + 1000}")
    ws.add_data_validation(dv_phase)

    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 14
    for col in range(4, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col)].width = 11

    ws.freeze_panes = ws.cell(row=first_data_row, column=4)


# ---------- Approved Changes ----------
def build_changes(wb):
    ws = wb.create_sheet("Approved Changes")
    ws.sheet_properties.tabColor = "F97316"

    instr = [
        "Log of all approved change requests that affect budget.",
        "Cost Impact: positive = budget added, negative = budget reduced. In $ (raw number).",
        "Approved Date: YYYY-MM-DD.",
    ]
    next_row = write_instruction_block(ws, instr, span_cols=6)

    headers = ["Change ID", "RU ID", "Description", "Cost Impact ($)", "Approved Date"]
    for col, h in enumerate(headers, start=1):
        ws.cell(row=next_row, column=col, value=h)
    style_header_row(ws, next_row, len(headers))

    sample = [
        ["CR-001", "RU001", "Added 2 senior developers for performance work",  450000, "2025-08-15"],
        ["CR-002", "RU003", "Scope reduction — removed migration phase 3",    -800000, "2025-11-02"],
    ]
    for r_off, row_data in enumerate(sample):
        for c_off, v in enumerate(row_data):
            cell = ws.cell(row=next_row + 1 + r_off, column=1 + c_off, value=v)
            cell.fill = SAMPLE_FILL
            cell.font = SAMPLE_FONT
            if c_off == 3:
                cell.number_format = '#,##0;[Red]-#,##0'

    widths = [12, 10, 60, 16, 14]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


# ---------- Per-RU sheet ----------
def build_ru_sheet(wb, ru_id: str, ru_name: str):
    ws = wb.create_sheet(ru_id)
    ws.sheet_properties.tabColor = "0EA5E9"

    instr = [
        f"This is the detail tab for {ru_id}. Three blocks below: Header, Resources, Monthly Summary.",
        "1) HEADER (rows below) — fill in RU metadata and FY rollups. Currency is $ raw (no symbol).",
        "2) RESOURCES — every person who charges to this RU. Month columns are pairs (hours, cost).",
        "3) MONTHLY SUMMARY — Baseline / EAC / Actuals / Variance per month for this RU.",
    ]
    next_row = write_instruction_block(ws, instr, span_cols=10)

    # ---- Block 1: Header ----
    ws.cell(row=next_row, column=1, value="HEADER BLOCK").font = SECTION_FONT
    next_row += 1

    header_pairs = [
        ("RU ID", ru_id),
        ("RU Name", ru_name),
        ("Phase", "Build"),
        ("Project Manager", "Jane Doe"),
        ("Total Budget", 5000000),
        ("Total Forecast (EAC)", 5250000),
        ("Total Variance", -250000),
    ]
    for i in range(NUM_FYS):
        fy = f"FY{(START_FY_YEAR + i) % 100:02d}"
        header_pairs += [
            (f"{fy} Budget", 0),
            (f"{fy} Actuals/Forecast", 0),
            (f"{fy} Variance", 0),
        ]

    for label, value in header_pairs:
        c1 = ws.cell(row=next_row, column=1, value=label)
        c1.font = Font(bold=True)
        c1.fill = PatternFill(start_color="E0E7FF", end_color="E0E7FF", fill_type="solid")
        c2 = ws.cell(row=next_row, column=2, value=value)
        c2.fill = SAMPLE_FILL
        c2.font = SAMPLE_FONT
        if isinstance(value, (int, float)) and label != "RU ID":
            c2.number_format = '#,##0;[Red]-#,##0'
        next_row += 1

    # Phase drop-down on the Phase row's value cell
    phase_row = None
    for i, (label, _) in enumerate(header_pairs):
        if label == "Phase":
            phase_row = next_row - len(header_pairs) + i
            break
    if phase_row:
        dv = DataValidation(type="list", formula1='"' + ",".join(PHASES) + '"', allow_blank=True)
        dv.add(f"B{phase_row}")
        ws.add_data_validation(dv)

    next_row += 2

    # ---- Block 2: Resources ----
    ws.cell(row=next_row, column=1, value="RESOURCES BLOCK").font = SECTION_FONT
    next_row += 1

    res_headers = ["Enterprise ID", "Name", "Role", "Level", "Country", "LCR"]
    for m in MONTHS:
        res_headers += [m, f"{m}_cost"]

    for col, h in enumerate(res_headers, start=1):
        ws.cell(row=next_row, column=col, value=h)
    style_header_row(ws, next_row, len(res_headers))
    res_header_row = next_row
    next_row += 1

    sample_resources = [
        ["EID00001", "Jordan Smith",  "Tech Lead",        "7-Manager",                  "AU", 220.00],
        ["EID00002", "Priya Patel",   "Senior Developer", "9-Team Lead/Consultant",     "IN",  85.00],
        ["EID00004", "Sam Reilly",    "Analyst",          "11-Analyst",                 "PH",  45.00],
    ]
    for row_data in sample_resources:
        for c_off, v in enumerate(row_data):
            cell = ws.cell(row=next_row, column=1 + c_off, value=v)
            cell.fill = SAMPLE_FILL
            cell.font = SAMPLE_FONT
            if c_off == 5:
                cell.number_format = '"$"#,##0.00'
        # Fill sample monthly hours/cost
        for j, _m in enumerate(MONTHS):
            hrs = 160
            cost = round(hrs * row_data[5], 2)
            hcell = ws.cell(row=next_row, column=7 + j * 2, value=hrs)
            ccell = ws.cell(row=next_row, column=8 + j * 2, value=cost)
            for cell in (hcell, ccell):
                cell.fill = SAMPLE_FILL
                cell.font = SAMPLE_FONT
            ccell.number_format = '#,##0'
        next_row += 1

    # Drop-downs on Level + Country
    first_res_row = res_header_row + 1
    last_res_row = first_res_row + 200
    dv_level = DataValidation(type="list", formula1='"' + ",".join(LEVELS) + '"', allow_blank=False)
    dv_level.add(f"D{first_res_row}:D{last_res_row}")
    ws.add_data_validation(dv_level)
    dv_country = DataValidation(type="list", formula1='"' + ",".join(COUNTRIES) + '"', allow_blank=True)
    dv_country.add(f"E{first_res_row}:E{last_res_row}")
    ws.add_data_validation(dv_country)

    next_row += 2

    # ---- Block 3: Monthly summary ----
    ws.cell(row=next_row, column=1, value="MONTHLY SUMMARY BLOCK").font = SECTION_FONT
    next_row += 1

    sum_headers = ["Month", "Baseline", "EAC", "Actuals", "Variance"]
    for col, h in enumerate(sum_headers, start=1):
        ws.cell(row=next_row, column=col, value=h)
    style_header_row(ws, next_row, len(sum_headers))
    next_row += 1

    for m in MONTHS:
        cells = [
            ws.cell(row=next_row, column=1, value=m),
            ws.cell(row=next_row, column=2, value=80000),
            ws.cell(row=next_row, column=3, value=82000),
            ws.cell(row=next_row, column=4, value=80500),
            ws.cell(row=next_row, column=5, value=-2000),
        ]
        for c in cells:
            c.fill = SAMPLE_FILL
            c.font = SAMPLE_FONT
        for c in cells[1:]:
            c.number_format = '#,##0;[Red]-#,##0'
        next_row += 1

    # Column widths
    widths = [16, 22, 24, 36, 10, 13]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for col in range(7, len(res_headers) + 1):
        ws.column_dimensions[get_column_letter(col)].width = 11

    ws.freeze_panes = ws.cell(row=res_header_row + 1, column=7)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    wb = openpyxl.Workbook()
    wb.remove(wb.active)  # drop default sheet

    build_instructions(wb)
    build_summary(wb)
    build_baseline(wb)
    build_roster(wb)
    build_payroll(wb)
    build_changes(wb)
    for ru_id, ru_name in RU_NAMES[:NUM_RU_TABS]:
        build_ru_sheet(wb, ru_id, ru_name)

    out = Path(__file__).parent / "Project_Resource_Tracker_Template.xlsx"
    wb.save(out)
    print(f"Generated: {out}  ({out.stat().st_size / 1024:.1f} KB)")
    print(f"Tabs: {wb.sheetnames}")


if __name__ == "__main__":
    main()
