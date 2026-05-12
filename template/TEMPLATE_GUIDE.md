# Resource & Cost Tracker — Template Guide

This guide explains how to fill in the Excel template for the Resource & Cost Tracker application. It is written for project managers and team leads who need to set up their project data from scratch.

---

## Table of Contents

1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Sheet-by-Sheet Reference](#sheet-by-sheet-reference)
   - [Summary](#1-summary-sheet)
   - [Baseline](#2-baseline-sheet)
   - [Resource Roster](#3-resource-roster-sheet)
   - [Actual Payroll](#4-actual-payroll-sheet)
   - [Approved Changes](#5-approved-changes-sheet)
   - [RU Detail Sheets](#6-ru-detail-sheets-wp001-wp002-etc)
4. [Data Format Requirements](#data-format-requirements)
5. [How to Add More RUs](#how-to-add-more-rus)
6. [Fiscal Year Boundaries](#fiscal-year-boundaries)
7. [Template Column to App Feature Mapping](#template-column-to-app-feature-mapping)
8. [Common Mistakes and How to Avoid Them](#common-mistakes-and-how-to-avoid-them)
9. [Step-by-Step: Fill In Your Data](#step-by-step-fill-in-your-data)
10. [Loading Into the App](#loading-into-the-app)

---

## Overview

The tracker application reads a single Excel workbook containing six types of sheets:

| Sheet | Purpose |
|-------|---------|
| **Summary** | High-level financial overview of every RU (Resource Unit / Work Package) |
| **Baseline** | The approved budget broken down by month |
| **Resource Roster** | Master list of all people, their rates, and locations |
| **Actual Payroll** | What has actually been charged to date |
| **Approved Changes** | Log of scope/budget changes after the original baseline |
| **RU Detail Sheets** (one per RU) | Per-team breakdown with individual resource hours |

The app expects specific sheet names, header positions, and data formats. This guide tells you exactly what goes where.

---

## Quick Start

1. Run the template generator:
   ```
   cd template/
   pip install openpyxl
   python generate_template.py --start-date 2024-07 --ru-count 5
   ```
2. Open the generated `template.xlsx` in Excel.
3. Replace the sample data with your real numbers (see the step-by-step section below).
4. Save the file as `.xlsx` or `.xlsm`.
5. Upload the file to the tracker app via the file upload feature.

---

## Sheet-by-Sheet Reference

### 1. Summary Sheet

**Purpose:** Provides a bird's-eye view of all RUs with their total and per-fiscal-year financial status.

**Layout:**
- Rows 1-2 are reserved for a title area (leave them as-is or add your project title).
- Row 3 contains the column headers.
- Row 4 onwards contains one row per RU.
- The final row must be a "Total" row with SUM formulas.

**Columns:**

| Column | Header | Required? | Description |
|--------|--------|-----------|-------------|
| A | # | Optional | Row number for reference |
| B | (spacer) | No | Leave blank |
| C | RU / Work Package | **Required** | The RU identifier. Must match the name of the corresponding RU detail sheet exactly. |
| D | Total Variance | Required | Baseline minus Actuals/Forecast across all years |
| E | Actuals + Forecast | Required | Total spent plus remaining forecast |
| F | Total ODE | Required | Total Original Delivery Estimate (baseline budget) |
| G | FY1 Variance | Required | Variance for the first fiscal year |
| H | FY1 Actuals | Required | Actual spend in FY1 |
| I | FY1 ODE | Required | Baseline budget for FY1 |
| J-L | FY2 Variance/Forecast/ODE | Required | Same structure for FY2 |
| M-O | FY3 Variance/Forecast/ODE | Required | Same structure for FY3 |
| P-R | FY4 Variance/Forecast/ODE | Required | Same structure for FY4 |

**Notes:**
- The name in column C is the link between this sheet and the RU detail sheets. Spelling must match exactly.
- If you have not yet completed a fiscal year, use forecast numbers in the Actuals column.
- A positive variance means under budget; a negative variance means over budget.

---

### 2. Baseline Sheet

**Purpose:** Records the approved budget allocation broken down by stream, phase, and month.

**Layout:**
- Row 1 is a title row.
- Row 2 contains the column headers.
- Row 3 onwards contains data rows.

**Fixed Columns (A-G):**

| Column | Header | Required? | Description |
|--------|--------|-----------|-------------|
| A | Source | Optional | Where the budget comes from (e.g., "Internal", "External") |
| B | Stream | Optional | High-level workstream grouping |
| C | Sub Stream | **Required** | The RU or sub-stream identifier. This is how the app groups baseline data. |
| D | Phase | Optional | Work phase (e.g., "Run", "Trans", "CU") |
| E | Comment | Optional | Free-text notes |
| F | Payroll DNP | Optional | Whether this line appears in payroll ("Y" or "N") |
| G | Total Budget | Required | The total budget for this line item across all months |

**Monthly Columns (H onwards):**
- Each column header must be an **Excel date value** (the 1st of each month).
- The date must be formatted as a date in Excel, not typed as text.
- Values are dollar amounts representing the budget allocated to that month.
- There should be one column per month for the duration of your project.

---

### 3. Resource Roster Sheet

**Purpose:** Master directory of all people who may be assigned to the project, with their cost rates.

**Layout:**
- Row 1 contains the column headers.
- Row 2 onwards contains one row per person.

**Columns:**

| Column | Header | Required? | Description |
|--------|--------|-----------|-------------|
| A | Enterprise ID | **Required** | Unique identifier for the person (e.g., employee ID) |
| B | OBU | Optional | Organizational Business Unit |
| C | Type / Cost Center Career Track | Optional | Career track and cost center information |
| D | Economic Profile | Optional | Onshore, Offshore, Nearshore, etc. |
| E | Level | **Required** | Seniority level (e.g., "Analyst", "Consultant", "Manager", "Senior Manager") |
| F | Bill Code | Optional | Billing code for charge-back |
| G | Loaded Cost Rate (Hour) | **Required** | Hourly rate in your base currency (including on-costs) |
| H | City | Optional | Work location city |
| I | LCR (Daily) | Optional | Daily loaded cost rate (typically hourly rate x working hours per day) |
| J | Work Hour | Optional | Standard working hours per day (e.g., 8.0) |
| K | Country | Optional | Country of the resource |

**Notes:**
- Enterprise IDs in this sheet should match the Enterprise IDs used in the RU detail sheets.
- The Loaded Cost Rate is used by the app to calculate costs from hours.

---

### 4. Actual Payroll Sheet

**Purpose:** Records what has actually been charged/paid, broken down by RU and month.

**Layout:**
- Row 1 (or the first row containing both "RU" and "Phase" text) is the header row. The app auto-detects this.
- Subsequent rows contain payroll data.

**Fixed Columns:**

| Column | Header | Required? | Description |
|--------|--------|-----------|-------------|
| A | RU | **Required** | RU identifier (must match Summary and RU sheet names) |
| B | Phase | Optional | Work phase |
| C | Security | Optional | Security classification flag ("Y" or "N") |
| D | Timesheet Month | Optional | The timesheet period |
| E | WBS | Optional | Work Breakdown Structure code |
| F | WMU Name | Optional | Work Management Unit name |

**Monthly Columns (G onwards):**
- Same monthly date columns as the Baseline sheet (Excel date values).
- Values are actual dollar amounts charged in each month.

---

### 5. Approved Changes Sheet

**Purpose:** Tracks all approved scope or budget changes after the original baseline was set.

**Layout:**
- Row 1 contains the column headers.
- Row 2 onwards contains one row per change.

**Columns:**

| Column | Header | Required? | Description |
|--------|--------|-----------|-------------|
| A | Change # | **Required** | Unique change request identifier (e.g., "CR-001") |
| B | Date | **Required** | Date the change was approved. Must be an Excel date value. |
| C | RU | **Required** | Which RU is affected |
| D | Description | Required | What the change involves |
| E | Impact ($) | Required | Dollar impact of the change (positive = increase, negative = decrease) |
| F | Status | Required | Current status (e.g., "Approved", "Pending", "Rejected") |
| G | Approved By | Optional | Name of the approver |

---

### 6. RU Detail Sheets (WP001, WP002, etc.)

**Purpose:** Each RU (Resource Unit / Work Package) gets its own sheet with monthly cost summaries and individual resource assignments.

**Sheet Name:** Must exactly match the value in column C of the Summary sheet.

**Layout:**

| Row(s) | Content |
|--------|---------|
| Row 1 | Monthly date columns starting from column H. Each cell is an Excel date (1st of the month). |
| Rows 2-3 | Metadata: "Workstream" label + value, "Team Name" label + value |
| Row 5 | "Overall" section label |
| Row 6 | "Overall Baseline" + monthly dollar values (from col H) |
| Row 7 | "EAC" (Estimate at Completion) + monthly dollar values |
| Row 8 | "Variance" + monthly values (formula: Baseline - EAC) |
| Rows 10+ | Phase-level breakdowns (optional, e.g., "Run", "Trans") with their own Baseline and EAC rows |
| Row 15 | Resource header row (see columns below) |
| Row 16+ | One row per resource with metadata and monthly hours |

**Resource Header Columns (Row 15):**

| Column | Header | Required? | Description |
|--------|--------|-----------|-------------|
| A | Enterprise ID | **Required** | Must match the Resource Roster. This is how the app links people across sheets. |
| B | Person Name | Optional | Display name |
| C | Role | Optional | Job role on this team |
| D | Level | Optional | Seniority level |
| E | Phase | Optional | Which phase they work on |
| F | Country | Optional | Location |
| G | LCR (AUD) | **Required** | Loaded cost rate per hour for this person on this RU |

**Monthly Columns (H onwards in resource rows):**
- These align with the date columns in Row 1.
- Values are **hours** (not dollars). The app multiplies hours by LCR to calculate cost.

---

## Data Format Requirements

These rules are critical. Violating them will cause the app to fail or produce incorrect results.

### Dates Must Be Excel Date Values

Every monthly column header (in Baseline, Actual Payroll, and RU detail sheets) must be a **real Excel date**, not text.

**Correct:** A cell containing `1/07/2024` formatted as a date (Excel stores this as a number internally).

**Wrong:** A cell containing the text string `"Jul-24"` or `"2024-07"` typed manually.

**How to check:** Click on a date cell and look at the formula bar. If it shows a date like `1/07/2024`, it is correct. If it shows text like `Jul-24`, it is wrong.

**How to fix:** Delete the text, type `1/7/2024`, then format the cell as `MMM-YY` to display it as `Jul-24`.

### Numbers Must Be Numbers

Dollar amounts and hours must be numeric values, not text. Do not include currency symbols, commas, or spaces in the cell value itself. Use Excel number formatting to display them with `$` signs.

### Sheet Names Must Match

The name of each RU detail sheet tab must exactly match the corresponding entry in Summary column C. This includes spelling, capitalisation, and spacing.

### Enterprise IDs Must Be Consistent

Use the same Enterprise ID string for a person across all sheets (Resource Roster, RU detail sheets). The app uses this as the key to link data.

---

## How to Add More RUs

1. **Create the RU detail sheet:**
   - Right-click an existing RU sheet tab and select "Move or Copy".
   - Check "Create a copy" and click OK.
   - Rename the new tab to your RU name (e.g., "WP004").
   - Update the Workstream, Team Name, and all data within the sheet.

2. **Add a row to the Summary sheet:**
   - Insert a new row above the "Total" row.
   - Enter the RU name in column C (must match the sheet tab name exactly).
   - Fill in the financial summary columns.
   - Update the SUM formulas in the Total row to include the new row.

3. **Add baseline entries (if applicable):**
   - Go to the Baseline sheet and add rows for the new RU in the "Sub Stream" column.

4. **Add payroll entries (if applicable):**
   - Go to the Actual Payroll sheet and add rows with the new RU name.

---

## Fiscal Year Boundaries

The app uses a configurable fiscal year start month. By default, it uses a **July-to-June fiscal year**:

| Fiscal Year | Start | End |
|-------------|-------|-----|
| FY24 | July 2023 | June 2024 |
| FY25 | July 2024 | June 2025 |
| FY26 | July 2025 | June 2026 |
| FY27 | July 2026 | June 2027 |

The FY columns in the Summary sheet (FY1 through FY4) correspond to these periods. When you fill in FY1 Variance/Actuals/ODE, these should reflect the totals for the first fiscal year covered by your project.

**If your fiscal year starts in a different month:** The template generator's `--start-date` flag controls the first month of data. Adjust your FY column labels and date ranges accordingly. The app determines FY boundaries from the date columns in the workbook.

---

## Template Column to App Feature Mapping

This table shows which app page or dashboard uses data from each template location.

| Template Sheet | Column / Data | App Page / Feature |
|----------------|---------------|--------------------|
| Summary | RU / Work Package (col C) | All pages - RU selector dropdown |
| Summary | Total Variance (col D) | Dashboard home, Traffic Light view |
| Summary | Actuals + Forecast (col E) | Dashboard home, FY Rollup |
| Summary | Total ODE (col F) | Dashboard home, FY Rollup |
| Summary | FY Variance/Actuals/ODE (G-R) | FY Rollup page, Period Comparison |
| Baseline | Sub Stream + monthly values | Baseline vs EAC charts, Variance Trend |
| Baseline | Phase | Phase breakdown filters |
| Resource Roster | Enterprise ID, Level, Country | Resource Analytics, Role Gaps |
| Resource Roster | Loaded Cost Rate | Cost Calculator, Rate Card page |
| Actual Payroll | RU + monthly values | Actuals tracking, Forecast Accuracy |
| Approved Changes | All columns | Approved Changes log view |
| RU Sheets | Overall Baseline/EAC/Variance | RU Detail page - summary charts |
| RU Sheets | Phase breakdowns | RU Detail page - phase-level analysis |
| RU Sheets | Resource rows (hours) | RU Detail - resource table, hours heatmap |
| RU Sheets | Resource rows (LCR) | Cost calculations, Scenario modelling |
| RU Sheets | Enterprise ID | Links to Resource Roster for enrichment |
| RU Sheets | Monthly hours | Forecast Input page, Bulk Forecast |
| RU Sheets | Role + Level | Role Gaps analysis, Resource page |
| RU Sheets | Country | Location breakdown charts |

**Feature-specific notes:**

- **Traffic Light page:** Uses Summary variance data to colour-code RUs (green/amber/red).
- **Scenario Modelling:** Reads RU sheet resources and allows what-if adjustments to hours, rates, and staffing.
- **Optimizer:** Uses resource data to suggest cost-saving reallocations.
- **Projections:** Uses historical actuals and forecast data to project future spend.
- **Forecast Accuracy:** Compares Actual Payroll against Baseline and EAC forecasts.
- **Roll Schedule:** Uses resource assignment dates to show team loading over time.
- **Compare page:** Uses period-over-period data from multiple FYs in the Summary sheet.

---

## Common Mistakes and How to Avoid Them

### 1. Dates entered as text
**Symptom:** The app shows no monthly data or reports 0 months found.
**Fix:** Re-enter dates as proper Excel dates. See the "Data Format Requirements" section above.

### 2. RU name mismatch between Summary and sheet tab
**Symptom:** The app lists an RU in the summary but shows "No data" when you click into it, or vice versa.
**Fix:** Ensure the value in Summary column C is character-for-character identical to the sheet tab name. Watch for trailing spaces.

### 3. Missing "Total" row in Summary
**Symptom:** The dashboard totals are missing or zero.
**Fix:** Add a row at the bottom of the Summary data with "Total" in column C and SUM formulas in columns D-R.

### 4. Enterprise IDs that don't match
**Symptom:** Resources show in the RU detail page but with no rate or enrichment data.
**Fix:** Use the exact same Enterprise ID string in both the Resource Roster and the RU sheets.

### 5. Hours entered where dollars are expected (or vice versa)
**Symptom:** Costs are wildly too high or too low.
**Fix:** RU sheet resource rows use **hours**. The Baseline, Actual Payroll, and Summary sheets use **dollars**. Do not mix them up.

### 6. Monthly columns not aligned across sheets
**Symptom:** Data appears shifted by one or more months.
**Fix:** All sheets that have monthly columns should use the same set of date values in the same column positions. The template generator ensures this automatically.

### 7. Deleting or renaming required sheets
**Symptom:** The app crashes on load with a "sheet not found" error.
**Fix:** Never rename "Summary", "Baseline", "Resource Roster", "Actual Payroll", or "Approved Changes". You may rename RU detail sheets, but update Summary column C to match.

### 8. Saving as CSV or older Excel format
**Symptom:** The app cannot read the file.
**Fix:** Always save as `.xlsx` or `.xlsm`. Do not use `.xls` (legacy) or `.csv`.

---

## Step-by-Step: Fill In Your Data

Follow these steps in order to populate the template with your project data.

### Step 1: Plan Your RU Structure

Before touching the spreadsheet, decide:
- How many RUs / Work Packages do you have?
- What will you name each one?
- What date range does your project cover?
- What fiscal year calendar do you follow?

Generate a template with the right number of RUs:
```
python generate_template.py --ru-count 8 --start-date 2024-07
```

### Step 2: Fill In the Resource Roster

Start here because other sheets reference this data.

1. Open the "Resource Roster" sheet.
2. Delete the sample rows.
3. For each person who will work on the project, add a row with:
   - Their Enterprise ID (this is the key identifier used everywhere)
   - Their level and loaded cost rate
   - Their location
4. You do not need to list every person upfront. You can add more later.

### Step 3: Fill In the RU Detail Sheets

For each RU sheet (WP001, WP002, etc.):

1. **Rename the tab** to match your RU naming convention.
2. **Update rows 2-3** with the correct Workstream and Team Name.
3. **Fill in row 6 (Overall Baseline):** Enter the approved monthly budget for this RU in each month column. These are dollar amounts.
4. **Fill in row 7 (EAC):** Enter the current Estimate at Completion for each month. For past months, this should be the actual spend. For future months, this is your forecast.
5. **Row 8 (Variance)** should auto-calculate if you keep the formulas.
6. **Fill in resource rows (row 16+):**
   - Enter the Enterprise ID (must match Resource Roster).
   - Enter the person's name, role, level, phase, country, and hourly LCR.
   - In the monthly columns, enter the number of **hours** that person is expected to (or did) work each month.
   - Add as many resource rows as needed.

### Step 4: Fill In the Baseline Sheet

1. Open the "Baseline" sheet.
2. Delete the sample rows.
3. For each budget line item, add a row with:
   - The Sub Stream value matching an RU name (this links it to the RU).
   - The total budget in column G.
   - The monthly budget allocation in the date columns.
4. You can have multiple rows per RU (e.g., different phases or sources).

### Step 5: Fill In the Summary Sheet

1. Open the "Summary" sheet.
2. Update the RU names in column C to match your RU sheet tab names.
3. Fill in the financial data for each FY.
4. Ensure the Total row formulas cover all data rows.

Tip: If you have already filled in the RU detail sheets, you can use formulas in the Summary to pull totals from each RU sheet rather than entering numbers manually.

### Step 6: Fill In Actual Payroll (if you have actuals)

1. Open the "Actual Payroll" sheet.
2. For each RU that has actual charges, add rows with:
   - The RU name in column A.
   - The actual dollar amounts in the monthly columns.
3. If your project has not started yet, you can leave this sheet empty.

### Step 7: Fill In Approved Changes (if any)

1. Open the "Approved Changes" sheet.
2. For each approved change request, add a row.
3. If there are no changes yet, leave this sheet with just the header row.

### Step 8: Verify and Save

1. Spot-check a few monthly values to make sure they are numbers, not text.
2. Click on a date header cell and confirm the formula bar shows a date.
3. Verify that every RU name in Summary column C has a matching sheet tab.
4. Save the file as `.xlsx` (or `.xlsm` if you have macros).

---

## Loading Into the App

1. Start the tracker application (see the project README for setup instructions).
2. Open the app in your browser (typically `http://localhost:3000`).
3. Use the file upload feature on the home page to upload your completed Excel file.
4. The app will parse all sheets and display your project data across the dashboards.

If the app reports errors during loading, check the console output for messages like "Failed to load sheet" or "sheet not found" and refer to the Common Mistakes section above.

---

## Generating a Fresh Template

You can regenerate the template at any time with different parameters:

```bash
# Default: 48 months starting July 2024, 3 RUs
python generate_template.py

# Custom: 36 months starting January 2025, 10 RUs
python generate_template.py --start-date 2025-01 --duration-months 36 --ru-count 10

# Custom output path
python generate_template.py --output /path/to/my_project_template.xlsx
```

The script requires Python 3 and the `openpyxl` package (`pip install openpyxl`).
