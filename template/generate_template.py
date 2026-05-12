#!/usr/bin/env python3
"""
Generate a blank Excel template (.xlsx) for the Resource & Cost Tracker.

This script creates a ready-to-fill workbook with all required sheets,
headers, formatting, and sample data. The output file can be loaded
directly into the tracker application.

Requirements:
    pip install openpyxl

Usage:
    python generate_template.py
    python generate_template.py --start-date 2024-07 --duration-months 48
    python generate_template.py --output my_project.xlsx --ru-count 5
"""

import argparse
import datetime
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
# Style constants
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
VARIANCE_FONT_POS = Font(color="006100")
VARIANCE_FONT_NEG = Font(color="9C0006")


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
    """Apply standard header styling to a cell."""
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
    cell.alignment = Alignment(horizontal="center", wrap_text=True)
    cell.border = THIN_BORDER


def set_col_width(ws, col_idx, width):
    """Set column width by 1-based index."""
    ws.column_dimensions[get_column_letter(col_idx)].width = width


# ===========================================================================
# Sheet builders
# ===========================================================================

def build_summary_sheet(wb: Workbook, ru_names: list[str]):
    """Build the Summary sheet with FY variance/actuals/ODE columns."""
    ws = wb.active
    ws.title = "Summary"

    # Title area (rows 1-2)
    ws.merge_cells("A1:R1")
    ws["A1"] = "EAC Resource Tracker - Summary"
    ws["A1"].font = TITLE_FONT
    ws["A1"].alignment = Alignment(horizontal="center")

    # Headers in row 3
    headers = [
        "#",           # A
        "",            # B (spacer)
        "RU / Work Package",  # C
        "Total Variance",     # D
        "Actuals + Forecast", # E
        "Total ODE",          # F
        "FY1 Variance",       # G
        "FY1 Actuals",        # H
        "FY1 ODE",            # I
        "FY2 Variance",       # J
        "FY2 Forecast",       # K
        "FY2 ODE",            # L
        "FY3 Variance",       # M
        "FY3 Forecast",       # N
        "FY3 ODE",            # O
        "FY4 Variance",       # P
        "FY4 Forecast",       # Q
        "FY4 ODE",            # R
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=col_idx, value=header)
        apply_header_style(cell)

    # Column widths
    set_col_width(ws, 1, 5)    # #
    set_col_width(ws, 2, 2)    # spacer
    set_col_width(ws, 3, 25)   # RU name
    for c in range(4, 19):
        set_col_width(ws, c, 16)

    # Sample data rows
    sample_data = {
        "WP001": [50000, 450000, 500000, 20000, 180000, 200000, 15000, 120000, 135000, 10000, 100000, 110000, 5000, 50000, 55000],
        "WP002": [30000, 270000, 300000, 10000, 90000, 100000, 8000, 72000, 80000, 7000, 63000, 70000, 5000, 45000, 50000],
        "WP003": [-10000, 210000, 200000, -5000, 105000, 100000, -3000, 53000, 50000, -1000, 31000, 30000, -1000, 21000, 20000],
    }

    data_start_row = 4
    for idx, ru_name in enumerate(ru_names):
        row = data_start_row + idx
        ws.cell(row=row, column=1, value=idx + 1).border = THIN_BORDER
        ws.cell(row=row, column=2, value="").border = THIN_BORDER
        ws.cell(row=row, column=3, value=ru_name).border = THIN_BORDER
        ws.cell(row=row, column=3).font = Font(bold=True)

        values = sample_data.get(ru_name, sample_data["WP001"])
        for col_offset, val in enumerate(values):
            cell = ws.cell(row=row, column=4 + col_offset, value=val)
            cell.number_format = MONEY_FORMAT
            cell.border = THIN_BORDER

    # TOTAL row
    total_row = data_start_row + len(ru_names)
    ws.cell(row=total_row, column=1, value="").border = THIN_BORDER
    ws.cell(row=total_row, column=2, value="").border = THIN_BORDER
    total_cell = ws.cell(row=total_row, column=3, value="Total")
    total_cell.font = TOTAL_FONT
    total_cell.fill = TOTAL_FILL
    total_cell.border = THIN_BORDER

    for col in range(4, 19):
        col_letter = get_column_letter(col)
        first_data = data_start_row
        last_data = total_row - 1
        formula = f"=SUM({col_letter}{first_data}:{col_letter}{last_data})"
        cell = ws.cell(row=total_row, column=col, value=formula)
        cell.number_format = MONEY_FORMAT
        cell.font = TOTAL_FONT
        cell.fill = TOTAL_FILL
        cell.border = THIN_BORDER

    # Freeze panes
    ws.freeze_panes = "D4"


def build_baseline_sheet(wb: Workbook, month_dates: list[datetime.datetime]):
    """Build the Baseline sheet with monthly date columns."""
    ws = wb.create_sheet("Baseline")

    # Row 1: title
    ws.merge_cells("A1:G1")
    ws["A1"] = "Baseline Budget Allocation"
    ws["A1"].font = TITLE_FONT

    # Row 2: headers
    fixed_headers = [
        ("A", "Source"),
        ("B", "Stream"),
        ("C", "Sub Stream"),
        ("D", "Phase"),
        ("E", "Comment"),
        ("F", "Payroll DNP"),
        ("G", "Total Budget"),
    ]
    for col_letter, header in fixed_headers:
        cell = ws[f"{col_letter}2"]
        cell.value = header
        apply_header_style(cell)

    set_col_width(ws, 1, 14)   # Source
    set_col_width(ws, 2, 14)   # Stream
    set_col_width(ws, 3, 18)   # Sub Stream
    set_col_width(ws, 4, 10)   # Phase
    set_col_width(ws, 5, 20)   # Comment
    set_col_width(ws, 6, 14)   # Payroll DNP
    set_col_width(ws, 7, 14)   # Total Budget

    # Monthly date columns starting at col H (index 8)
    for i, dt in enumerate(month_dates):
        col_idx = 8 + i
        cell = ws.cell(row=2, column=col_idx, value=dt)
        cell.number_format = "MMM-YY"
        apply_header_style(cell)
        set_col_width(ws, col_idx, 12)

    # Sample data rows
    samples = [
        ["Internal", "Managed Service", "WP001", "Run", "BAU support", "Y", 500000],
        ["Internal", "Managed Service", "WP002", "Trans", "Migration project", "Y", 300000],
        ["External", "Projects", "WP003", "CU", "Enhancement work", "N", 200000],
    ]

    for row_idx, sample in enumerate(samples, start=3):
        for col_idx, val in enumerate(sample, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = THIN_BORDER
            if col_idx in (6, 7):
                cell.number_format = MONEY_FORMAT

        # Sample monthly values (spread evenly)
        total_budget = sample[6]
        monthly_val = round(total_budget / len(month_dates))
        for i in range(len(month_dates)):
            cell = ws.cell(row=row_idx, column=8 + i, value=monthly_val)
            cell.number_format = MONEY_FORMAT
            cell.border = THIN_BORDER

    ws.freeze_panes = "H3"


def build_resource_roster_sheet(wb: Workbook):
    """Build the Resource Roster sheet."""
    ws = wb.create_sheet("Resource Roster")

    headers = [
        "Enterprise ID",
        "OBU",
        "Type / Cost Center Career Track",
        "Economic Profile",
        "Level",
        "Bill Code",
        "Loaded Cost Rate (Hour)",
        "City",
        "LCR (Daily)",
        "Work Hour",
        "Country",
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        apply_header_style(cell)

    widths = [18, 12, 30, 18, 10, 14, 22, 16, 14, 12, 14]
    for col_idx, w in enumerate(widths, start=1):
        set_col_width(ws, col_idx, w)

    samples = [
        ["E001234", "Technology", "Consulting / 1234 / MC", "Onshore", "Senior Manager", "BC001", 185.50, "Sydney", 1484.00, 8.0, "Australia"],
        ["E005678", "Technology", "Consulting / 1234 / MC", "Onshore", "Manager", "BC002", 155.00, "Melbourne", 1240.00, 8.0, "Australia"],
        ["E009012", "Technology", "Consulting / 5678 / TC", "Offshore", "Analyst", "BC003", 45.00, "Manila", 360.00, 8.0, "Philippines"],
        ["E003456", "Technology", "Consulting / 1234 / MC", "Nearshore", "Consultant", "BC004", 85.00, "Bangalore", 680.00, 8.0, "India"],
        ["E007890", "Technology", "Advisory / 9012 / FS", "Onshore", "Senior Analyst", "BC005", 120.00, "Canberra", 960.00, 8.0, "Australia"],
    ]

    for row_idx, sample in enumerate(samples, start=2):
        for col_idx, val in enumerate(sample, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = THIN_BORDER
            if col_idx in (7, 9):
                cell.number_format = MONEY_FORMAT_DECIMAL

    ws.freeze_panes = "A2"


def build_actual_payroll_sheet(wb: Workbook, month_dates: list[datetime.datetime]):
    """Build the Actual Payroll sheet."""
    ws = wb.create_sheet("Actual Payroll")

    fixed_headers = ["RU", "Phase", "Security", "Timesheet Month", "WBS", "WMU Name"]

    for col_idx, header in enumerate(fixed_headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        apply_header_style(cell)

    widths = [14, 10, 10, 16, 14, 18]
    for col_idx, w in enumerate(widths, start=1):
        set_col_width(ws, col_idx, w)

    # Monthly date columns starting at col 7
    for i, dt in enumerate(month_dates):
        col_idx = 7 + i
        cell = ws.cell(row=1, column=col_idx, value=dt)
        cell.number_format = "MMM-YY"
        apply_header_style(cell)
        set_col_width(ws, col_idx, 12)

    # Sample rows
    samples = [
        ["WP001", "Run", "N", "2024-07", "WBS-001", "Infrastructure"],
        ["WP002", "Trans", "Y", "2024-07", "WBS-002", "Application Services"],
    ]

    for row_idx, sample in enumerate(samples, start=2):
        for col_idx, val in enumerate(sample, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = THIN_BORDER

        # Sample monthly values
        for i in range(min(6, len(month_dates))):
            cell = ws.cell(row=row_idx, column=7 + i, value=round(15000 + row_idx * 3000))
            cell.number_format = MONEY_FORMAT
            cell.border = THIN_BORDER

    ws.freeze_panes = "G2"


def build_approved_changes_sheet(wb: Workbook):
    """Build the Approved Changes sheet."""
    ws = wb.create_sheet("Approved Changes")

    headers = ["Change #", "Date", "RU", "Description", "Impact ($)", "Status", "Approved By"]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        apply_header_style(cell)

    widths = [12, 14, 14, 40, 14, 12, 18]
    for col_idx, w in enumerate(widths, start=1):
        set_col_width(ws, col_idx, w)

    # Sample row
    sample = ["CR-001", datetime.datetime(2024, 9, 15), "WP001", "Additional FTE for migration support", 45000, "Approved", "Jane Smith"]
    for col_idx, val in enumerate(sample, start=1):
        cell = ws.cell(row=2, column=col_idx, value=val)
        cell.border = THIN_BORDER
        if col_idx == 2:
            cell.number_format = "YYYY-MM-DD"
        if col_idx == 5:
            cell.number_format = MONEY_FORMAT

    ws.freeze_panes = "A2"


def build_ru_sheet(wb: Workbook, ru_name: str, month_dates: list[datetime.datetime], index: int):
    """Build a single RU / Work Package detail sheet."""
    ws = wb.create_sheet(ru_name)

    month_start_col = 6  # Column F onwards for monthly data

    # -----------------------------------------------------------------------
    # Row 1: Monthly date headers (starting at col F)
    # -----------------------------------------------------------------------
    for i, dt in enumerate(month_dates):
        col_idx = month_start_col + i
        cell = ws.cell(row=1, column=col_idx, value=dt)
        cell.number_format = "MMM-YY"
        apply_header_style(cell)
        set_col_width(ws, col_idx, 12)

    # -----------------------------------------------------------------------
    # Rows 2-3: Title / metadata area
    # -----------------------------------------------------------------------
    ws.cell(row=2, column=1, value="Workstream").font = LABEL_FONT
    ws.cell(row=2, column=2, value="Managed Service")
    ws.cell(row=3, column=1, value="Team Name").font = LABEL_FONT
    ws.cell(row=3, column=2, value=f"Team {ru_name}")

    set_col_width(ws, 1, 16)
    set_col_width(ws, 2, 18)
    set_col_width(ws, 3, 14)
    set_col_width(ws, 4, 10)
    set_col_width(ws, 5, 16)

    # -----------------------------------------------------------------------
    # Row 5: "Overall" section label
    # -----------------------------------------------------------------------
    ws.cell(row=5, column=1, value="Overall").font = SUBTITLE_FONT

    # -----------------------------------------------------------------------
    # Row 6: Overall Baseline
    # -----------------------------------------------------------------------
    ws.cell(row=6, column=1, value="Overall Baseline").font = LABEL_FONT
    base_monthly = round((100000 + index * 50000) / len(month_dates))
    for i in range(len(month_dates)):
        cell = ws.cell(row=6, column=month_start_col + i, value=base_monthly)
        cell.number_format = MONEY_FORMAT
        cell.border = THIN_BORDER

    # -----------------------------------------------------------------------
    # Row 7: EAC (Estimate at Completion)
    # -----------------------------------------------------------------------
    ws.cell(row=7, column=1, value="EAC").font = LABEL_FONT
    eac_monthly = round(base_monthly * (0.9 + index * 0.05))
    for i in range(len(month_dates)):
        cell = ws.cell(row=7, column=month_start_col + i, value=eac_monthly)
        cell.number_format = MONEY_FORMAT
        cell.border = THIN_BORDER

    # -----------------------------------------------------------------------
    # Row 8: Variance (formula = Baseline - EAC)
    # -----------------------------------------------------------------------
    ws.cell(row=8, column=1, value="Variance").font = LABEL_FONT
    for i in range(len(month_dates)):
        col_letter = get_column_letter(month_start_col + i)
        formula = f"={col_letter}6-{col_letter}7"
        cell = ws.cell(row=8, column=month_start_col + i, value=formula)
        cell.number_format = MONEY_FORMAT
        cell.border = THIN_BORDER

    # -----------------------------------------------------------------------
    # Rows 10-13: Phase sections (optional example)
    # -----------------------------------------------------------------------
    phases = ["Run", "Trans"]
    phase_row = 10
    for phase in phases:
        ws.cell(row=phase_row, column=1, value=phase).font = SUBTITLE_FONT
        phase_row += 1
        ws.cell(row=phase_row, column=1, value=f"Baseline ({phase.upper()})").font = LABEL_FONT
        phase_base = round(base_monthly * 0.5)
        for i in range(len(month_dates)):
            cell = ws.cell(row=phase_row, column=month_start_col + i, value=phase_base)
            cell.number_format = MONEY_FORMAT
        phase_row += 1
        ws.cell(row=phase_row, column=1, value="EAC").font = LABEL_FONT
        phase_eac = round(phase_base * 0.95)
        for i in range(len(month_dates)):
            cell = ws.cell(row=phase_row, column=month_start_col + i, value=phase_eac)
            cell.number_format = MONEY_FORMAT
        phase_row += 1

    # -----------------------------------------------------------------------
    # Row 15: Resource header row
    # -----------------------------------------------------------------------
    resource_header_row = 15
    resource_headers = [
        "Enterprise ID",
        "Person Name",
        "Role",
        "Level",
        "Phase",
        # Col F onwards = monthly dates (already in row 1)
    ]
    # Additional metadata columns after the fixed ones but before monthly data
    # We put Country and LCR (AUD) in cols that don't collide with monthly
    # The app expects: Enterprise ID, then metadata, then monthly hours
    # Layout: A=Enterprise ID, B=Person Name, C=Role, D=Level, E=Phase,
    #         F onwards = monthly columns (dates from row 1)
    # We also need Country and LCR accessible -- put them right before monthly
    # Actually the real sheets have them integrated. Let's match the data_loader:
    # "Enterprise ID", then other metadata cols, then monthly hours
    # The loader scans for "Enterprise ID" then reads col_map from that row.
    resource_headers_full = [
        "Enterprise ID",  # A
        "Person Name",    # B
        "Role",           # C
        "Level",          # D
        "Phase",          # E
        "Country",        # col after Phase but we need to not conflict with monthly
        "LCR (AUD)",
    ]

    # Since monthly dates start at col F (index 6) in row 1, but the resource
    # header is in row 15, we need to decide: do we put metadata in A-E and
    # then monthly starting at F? Or do we add Country/LCR?
    #
    # Looking at the data_loader, it reads col_map from the header row and
    # separately reads month_cols from row 1. So the resource header row can
    # have Country and LCR in columns that overlap with month positions --
    # the loader distinguishes by checking if the header row cell is a string
    # vs the month row cell being a datetime.
    #
    # Safest approach: put all metadata in A-E, then monthly starts at F.
    # Put Country + LCR as additional columns in the resource header.
    # Actually, let's check the real loader more carefully:
    #   - month_cols comes from ROW 1 positions
    #   - resource col_map comes from the Enterprise ID header row positions
    #   - If a position has both a month and a resource header string, the
    #     loader captures both independently
    # So Country/LCR should go BEFORE the monthly columns start.
    # But monthly starts at col F (6). We have A-E for 5 cols.
    # Let's expand: put Country in col F, LCR in col G, then monthly from col H.
    # BUT row 1 has dates starting at col F...
    # The solution: start monthly dates at a later column to leave room.

    # Let's redefine: monthly dates in row 1 start at col H (column 8)
    # This gives us A-G for metadata in the resource rows.
    # We need to rebuild the date headers with this offset.
    # Actually, looking at the spec again: "Row 1: Monthly date columns starting from Col F"
    # and "Columns: Enterprise ID, Person Name, Role, Level, Phase, Country, LCR (AUD), then monthly"
    # So the resource row metadata goes A-G, monthly from H. But row 1 dates from F.
    # The loader reads month_cols from row 1 regardless of resource header positions.
    # This is fine -- the month cols in the resource data rows will align with row 1 dates.

    # Re-do: keep row 1 dates from col F as specified, but resource metadata in A-G.
    # The data in resource rows at cols F-G will be Country and LCR, not monthly data.
    # Monthly hours in resource rows start at col H and correspond to row 1 dates at col H+.
    # Wait, but row 1 dates START at col F. So col F in row 1 = first month, col F in row 16 = Country.
    # The loader uses the COLUMN INDEX from row 1's month_cols dict to read from every row.
    # That means if row 1 col F = Jul-2024, the loader reads row 16 col F expecting a number.
    # But if row 16 col F = "Australia" (country), the loader gets a string and sets 0.
    # This breaks things.

    # Correct approach: the metadata columns (Country, LCR) must be BEFORE the first
    # monthly column. So if monthly starts at col F, metadata must fit in A-E.
    # 5 columns = Enterprise ID, Person Name, Role, Level, Phase.
    # Country and LCR need to go somewhere. In the real workbook they're in the
    # resource header row but at non-month-column positions. Let me re-read the loader:
    #   for i, name in col_map.items():
    #       if name == "LCR (AUD)": record["lcr"] = vals[i]
    # It just uses the col_map. And for monthly:
    #   for idx, month_key in month_cols.items():
    #       hours = vals[idx]
    # So if col 6 (F) is a month in row 1 AND is "Country" in the resource header,
    # the loader will try to read vals[6] as BOTH a regular col AND a monthly col.
    # The col_map entry for col 6 = "Country" gets stored as record["Country"].
    # The month_cols entry for col 6 tries to read vals[6] as hours -- gets "Australia" -> 0.
    # That's actually OK for monthly_hours (it becomes 0). Country gets captured in col_map.
    # The LCR is accessed specially: if name == "LCR (AUD)": record["lcr"] = vals[i].
    # So it works, but the monthly hours for those columns will always be 0.
    # In the real workbook, the monthly dates in row 1 probably start AFTER the metadata.

    # Let me just match the real workbook pattern: metadata in A-G, monthly from H.
    # Row 1 dates also start from H (not F). Let me adjust.

    # Actually, re-reading the user spec: "Row 1: Monthly date columns starting from Col F"
    # and the resource row has "Enterprise ID, Person Name, Role, Level, Phase, Country, LCR (AUD),
    # then monthly date columns". If we have 7 metadata cols (A-G), monthly from H,
    # then row 1 dates should also start from H to align. But the spec says F.
    # Let's just start dates from col H to make things work properly with the loader,
    # and document that cols F-G in row 1 are blank.

    # Final decision: monthly dates in row 1 from col H (8). This is cleaner.
    # Resource metadata: A=EID, B=Name, C=Role, D=Level, E=Phase, F=Country, G=LCR(AUD)
    # Monthly hours in resource rows: col H onwards, aligned with row 1 dates.

    # We need to redo row 1 dates and overall/variance sections.
    # Let's use month_start_col = 8 throughout this function.

    # -- REDO: clear what we wrote and restart with month_start_col = 8 --
    # Actually we already wrote rows 1-13 with month_start_col=6. Let's just
    # rebuild the sheet from scratch.

    # Remove and recreate
    wb.remove(ws)
    ws = wb.create_sheet(ru_name)

    month_start_col = 8  # Column H

    # Row 1: Monthly date headers (starting at col H)
    for i, dt in enumerate(month_dates):
        col_idx = month_start_col + i
        cell = ws.cell(row=1, column=col_idx, value=dt)
        cell.number_format = "MMM-YY"
        apply_header_style(cell)
        set_col_width(ws, col_idx, 12)

    # Set metadata column widths
    col_widths = [18, 18, 16, 14, 10, 14, 14]  # A-G
    for ci, w in enumerate(col_widths, start=1):
        set_col_width(ws, ci, w)

    # Rows 2-3: Title / metadata
    ws.cell(row=2, column=1, value="Workstream").font = LABEL_FONT
    ws.cell(row=2, column=2, value="Managed Service")
    ws.cell(row=3, column=1, value="Team Name").font = LABEL_FONT
    ws.cell(row=3, column=2, value=f"Team {ru_name}")

    # Row 5: Overall label
    ws.cell(row=5, column=1, value="Overall").font = SUBTITLE_FONT

    # Row 6: Overall Baseline
    ws.cell(row=6, column=1, value="Overall Baseline").font = LABEL_FONT
    base_monthly = round((100000 + index * 50000) / len(month_dates))
    for i in range(len(month_dates)):
        cell = ws.cell(row=6, column=month_start_col + i, value=base_monthly)
        cell.number_format = MONEY_FORMAT
        cell.border = THIN_BORDER

    # Row 7: EAC
    ws.cell(row=7, column=1, value="EAC").font = LABEL_FONT
    eac_monthly = round(base_monthly * (0.9 + index * 0.05))
    for i in range(len(month_dates)):
        cell = ws.cell(row=7, column=month_start_col + i, value=eac_monthly)
        cell.number_format = MONEY_FORMAT
        cell.border = THIN_BORDER

    # Row 8: Variance formula
    ws.cell(row=8, column=1, value="Variance").font = LABEL_FONT
    for i in range(len(month_dates)):
        col_letter = get_column_letter(month_start_col + i)
        cell = ws.cell(row=8, column=month_start_col + i, value=f"={col_letter}6-{col_letter}7")
        cell.number_format = MONEY_FORMAT
        cell.border = THIN_BORDER

    # Rows 10-13: Phase sections
    phases = ["Run", "Trans"]
    phase_row = 10
    for phase in phases:
        ws.cell(row=phase_row, column=1, value=phase).font = SUBTITLE_FONT
        phase_row += 1
        ws.cell(row=phase_row, column=1, value=f"Baseline ({phase.upper()})").font = LABEL_FONT
        pb = round(base_monthly * 0.5)
        for i in range(len(month_dates)):
            cell = ws.cell(row=phase_row, column=month_start_col + i, value=pb)
            cell.number_format = MONEY_FORMAT
        phase_row += 1
        ws.cell(row=phase_row, column=1, value="EAC").font = LABEL_FONT
        pe = round(pb * 0.95)
        for i in range(len(month_dates)):
            cell = ws.cell(row=phase_row, column=month_start_col + i, value=pe)
            cell.number_format = MONEY_FORMAT
        phase_row += 1

    # Row 15: Resource header row
    resource_header_row = 15
    res_headers = ["Enterprise ID", "Person Name", "Role", "Level", "Phase", "Country", "LCR (AUD)"]
    for ci, h in enumerate(res_headers, start=1):
        cell = ws.cell(row=resource_header_row, column=ci, value=h)
        apply_header_style(cell)

    # Monthly headers repeated in the resource header row for clarity
    for i, dt in enumerate(month_dates):
        col_idx = month_start_col + i
        cell = ws.cell(row=resource_header_row, column=col_idx, value=dt)
        cell.number_format = "MMM-YY"
        apply_header_style(cell)

    # Sample resources (rows 16-18)
    resource_samples = [
        ["E001234", "Alice Johnson", "Tech Lead", "Senior Manager", "Run", "Australia", 185.50],
        ["E005678", "Bob Chen", "Developer", "Consultant", "Run", "India", 85.00],
        ["E009012", "Carol Davis", "Analyst", "Analyst", "Trans", "Philippines", 45.00],
    ]

    for r_idx, res in enumerate(resource_samples):
        row = resource_header_row + 1 + r_idx
        for ci, val in enumerate(res, start=1):
            cell = ws.cell(row=row, column=ci, value=val)
            cell.border = THIN_BORDER
            if ci == 7:  # LCR
                cell.number_format = MONEY_FORMAT_DECIMAL

        # Monthly hours (sample: 160 hours/month for first 12 months, 0 after)
        base_hours = [160, 120, 80][r_idx]
        for i in range(len(month_dates)):
            hours = base_hours if i < 24 else 0
            cell = ws.cell(row=row, column=month_start_col + i, value=hours)
            cell.number_format = HOURS_FORMAT
            cell.border = THIN_BORDER

    ws.freeze_panes = f"H{resource_header_row + 1}"


# ===========================================================================
# Main generator
# ===========================================================================

def generate_workbook(
    start_date: str = "2024-07",
    duration_months: int = 48,
    output_path: str = "template.xlsx",
    ru_count: int = 3,
):
    """Generate the complete template workbook."""
    wb = Workbook()
    month_dates = generate_month_dates(start_date, duration_months)

    # Generate RU names
    ru_names = [f"WP{str(i+1).zfill(3)}" for i in range(ru_count)]

    print(f"Generating template: {output_path}")
    print(f"  Start date:   {start_date}")
    print(f"  Duration:     {duration_months} months")
    print(f"  Date range:   {month_dates[0].strftime('%b %Y')} - {month_dates[-1].strftime('%b %Y')}")
    print(f"  RU count:     {ru_count}")
    print()

    # Build sheets
    print("  [1/6] Summary sheet...")
    build_summary_sheet(wb, ru_names)

    print("  [2/6] Baseline sheet...")
    build_baseline_sheet(wb, month_dates)

    print("  [3/6] Resource Roster sheet...")
    build_resource_roster_sheet(wb)

    print("  [4/6] Actual Payroll sheet...")
    build_actual_payroll_sheet(wb, month_dates)

    print("  [5/6] Approved Changes sheet...")
    build_approved_changes_sheet(wb)

    print(f"  [6/6] RU detail sheets ({ru_count})...")
    for idx, ru_name in enumerate(ru_names):
        print(f"         - {ru_name}")
        build_ru_sheet(wb, ru_name, month_dates, idx)

    # Save
    wb.save(output_path)
    print()
    print(f"Template saved to: {output_path}")
    print()
    print("=" * 60)
    print("NEXT STEPS")
    print("=" * 60)
    print()
    print("1. Open the generated .xlsx file in Excel")
    print("2. Replace the sample data with your real project data")
    print("3. See TEMPLATE_GUIDE.md for detailed instructions")
    print("4. Upload the completed file to the tracker app")
    print()
    print("IMPORTANT REMINDERS:")
    print("  - Keep date columns as Excel date values (not text)")
    print("  - Do not rename the fixed sheets (Summary, Baseline, etc.)")
    print("  - RU sheet names must match the names in Summary col C")
    print("  - Save as .xlsx or .xlsm before uploading")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a blank Excel template for the Resource & Cost Tracker.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python generate_template.py
  python generate_template.py --start-date 2025-01 --duration-months 36
  python generate_template.py --output project_alpha.xlsx --ru-count 10
        """,
    )
    parser.add_argument(
        "--start-date",
        default="2024-07",
        help="Start date in YYYY-MM format (default: 2024-07)",
    )
    parser.add_argument(
        "--duration-months",
        type=int,
        default=48,
        help="Number of months to include (default: 48)",
    )
    parser.add_argument(
        "--output",
        default="template.xlsx",
        help="Output file path (default: template.xlsx)",
    )
    parser.add_argument(
        "--ru-count",
        type=int,
        default=3,
        help="Number of RU/Work Package sheets to create (default: 3)",
    )

    args = parser.parse_args()

    # Validate start date
    try:
        parts = args.start_date.split("-")
        if len(parts) != 2:
            raise ValueError
        int(parts[0])
        int(parts[1])
    except (ValueError, IndexError):
        print(f"ERROR: Invalid start date '{args.start_date}'. Use YYYY-MM format (e.g., 2024-07).")
        sys.exit(1)

    if args.duration_months < 1 or args.duration_months > 120:
        print(f"ERROR: Duration must be between 1 and 120 months. Got {args.duration_months}.")
        sys.exit(1)

    if args.ru_count < 1 or args.ru_count > 100:
        print(f"ERROR: RU count must be between 1 and 100. Got {args.ru_count}.")
        sys.exit(1)

    generate_workbook(
        start_date=args.start_date,
        duration_months=args.duration_months,
        output_path=args.output,
        ru_count=args.ru_count,
    )


if __name__ == "__main__":
    main()
