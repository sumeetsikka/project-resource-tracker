"""
data_loader.py — Parse the Excel workbook into an in-memory DataStore.
"""
from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import openpyxl

from config import DEFAULT_FILE_PATHS, CURRENT_MONTH


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class Resource:
    enterprise_id: str
    name: str
    role: str
    level: str
    country: str
    lcr: float
    status: str          # Active, Rolling Off, Vacancy, TBD, Active-SC
    start_date: str      # YYYY-MM or ""
    end_date: str        # YYYY-MM or ""
    ru_id: str
    monthly_hours: Dict[str, float] = field(default_factory=dict)   # YYYY-MM -> hours
    monthly_cost: Dict[str, float] = field(default_factory=dict)    # YYYY-MM -> cost
    ru_ids: List[str] = field(default_factory=list)                 # all RU assignments (cross-RU)


@dataclass
class MonthlySummary:
    month: str
    baseline: float
    eac: float
    actuals: float
    variance: float


@dataclass
class RUDetail:
    ru_id: str
    name: str
    phase: str
    pm: str
    total_budget: float
    total_forecast: float
    total_actuals: float
    variance: float
    fy_data: Dict[str, dict]          # "FY2024" -> {budget, actuals, forecast, variance}
    monthly_summary: List[MonthlySummary]
    resources: List[str]              # enterprise_ids


@dataclass
class DataStore:
    file_path: str = ""
    ru_ids: List[str] = field(default_factory=list)
    ru_details: Dict[str, RUDetail] = field(default_factory=dict)
    resources: Dict[str, Resource] = field(default_factory=dict)   # enterprise_id -> Resource
    baseline: Dict[str, Dict[str, float]] = field(default_factory=dict)  # ru_id -> {month -> $}
    changes: List[dict] = field(default_factory=list)
    month_cols: List[str] = field(default_factory=list)
    current_file: str = ""
    last_modified: float = 0.0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------
store = DataStore()
_load_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _safe_float(val, default=0.0) -> float:
    try:
        if val is None or val == "":
            return default
        return float(val)
    except (ValueError, TypeError):
        return default


def _safe_str(val, default="") -> str:
    if val is None:
        return default
    return str(val).strip()


def _is_month_col(s: str) -> bool:
    """Return True if string looks like YYYY-MM."""
    if not isinstance(s, str):
        return False
    s = s.strip()
    if len(s) == 7 and s[4] == "-":
        try:
            int(s[:4])
            int(s[5:])
            return True
        except ValueError:
            pass
    return False


def _is_cost_col(s: str) -> bool:
    """Return True if string looks like YYYY-MM_cost."""
    if not isinstance(s, str):
        return False
    s = s.strip()
    return s.endswith("_cost") and _is_month_col(s[:7])


def _col_letters_to_values(ws, row: int) -> list:
    """Return list of cell values for entire row."""
    return [ws.cell(row=row, column=c).value for c in range(1, ws.max_column + 1)]


# ---------------------------------------------------------------------------
# Sheet parsers
# ---------------------------------------------------------------------------

def _parse_summary(ws, ds: DataStore):
    headers = [_safe_str(ws.cell(row=1, column=c).value) for c in range(1, ws.max_column + 1)]
    for row in range(2, ws.max_row + 1):
        ru_id = _safe_str(ws.cell(row=row, column=1).value)
        if not ru_id or ru_id.lower() == "total":
            continue
        if ru_id not in ds.ru_ids:
            ds.ru_ids.append(ru_id)


def _parse_baseline(ws, ds: DataStore):
    headers = [ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)]
    month_indices = []
    for c_idx, h in enumerate(headers):
        if _is_month_col(_safe_str(h)):
            month_indices.append((c_idx + 1, _safe_str(h)))  # (col_num, month_str)
            if _safe_str(h) not in ds.month_cols:
                ds.month_cols.append(_safe_str(h))

    ds.month_cols.sort()

    for row in range(2, ws.max_row + 1):
        ru_id = _safe_str(ws.cell(row=row, column=1).value)
        if not ru_id:
            continue
        if ru_id not in ds.baseline:
            ds.baseline[ru_id] = {}
        for col_num, month in month_indices:
            val = _safe_float(ws.cell(row=row, column=col_num).value)
            ds.baseline[ru_id][month] = val
        if ru_id not in ds.ru_ids:
            ds.ru_ids.append(ru_id)


def _parse_resource_roster(ws, ds: DataStore):
    headers = [_safe_str(ws.cell(row=1, column=c).value) for c in range(1, ws.max_column + 1)]

    def find_col(names):
        for name in names:
            for i, h in enumerate(headers):
                if h.lower() == name.lower():
                    return i + 1
        return None

    col_eid = find_col(["Enterprise ID", "EnterpriseID", "ID"])
    col_name = find_col(["Name"])
    col_role = find_col(["Role"])
    col_level = find_col(["Level"])
    col_country = find_col(["Country"])
    col_lcr = find_col(["LCR ($/hr)", "LCR", "Rate"])
    col_status = find_col(["Status"])
    col_start = find_col(["Start Date", "StartDate"])
    col_end = find_col(["End Date", "EndDate"])

    for row in range(2, ws.max_row + 1):
        eid = _safe_str(ws.cell(row=row, column=col_eid).value) if col_eid else ""
        if not eid:
            continue
        name = _safe_str(ws.cell(row=row, column=col_name).value) if col_name else ""
        role = _safe_str(ws.cell(row=row, column=col_role).value) if col_role else ""
        level = _safe_str(ws.cell(row=row, column=col_level).value) if col_level else ""
        country = _safe_str(ws.cell(row=row, column=col_country).value) if col_country else ""
        lcr = _safe_float(ws.cell(row=row, column=col_lcr).value) if col_lcr else 0.0
        status = _safe_str(ws.cell(row=row, column=col_status).value) if col_status else "Active"
        start_date = _safe_str(ws.cell(row=row, column=col_start).value) if col_start else ""
        end_date = _safe_str(ws.cell(row=row, column=col_end).value) if col_end else ""

        res = Resource(
            enterprise_id=eid,
            name=name,
            role=role,
            level=level,
            country=country,
            lcr=lcr,
            status=status,
            start_date=start_date,
            end_date=end_date,
            ru_id="",  # will be updated from Actual Payroll or RU sheets
        )
        ds.resources[eid] = res


def _parse_actual_payroll(ws, ds: DataStore):
    headers = [ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)]

    # Build column index
    month_cols = {}   # month -> col_num (hours)
    cost_cols = {}    # month -> col_num (cost)
    col_ru_id = None
    col_phase = None
    col_eid = None

    for c_idx, h in enumerate(headers):
        hs = _safe_str(h)
        if hs.lower() == "ru id":
            col_ru_id = c_idx + 1
        elif hs.lower() == "phase":
            col_phase = c_idx + 1
        elif hs.lower() == "enterprise id":
            col_eid = c_idx + 1
        elif _is_cost_col(hs):
            month = hs[:7]
            cost_cols[month] = c_idx + 1
        elif _is_month_col(hs):
            month_cols[hs] = c_idx + 1

    if not col_eid:
        return

    for row in range(2, ws.max_row + 1):
        eid = _safe_str(ws.cell(row=row, column=col_eid).value) if col_eid else ""
        if not eid:
            continue

        ru_id = _safe_str(ws.cell(row=row, column=col_ru_id).value) if col_ru_id else ""

        # Ensure resource exists
        if eid not in ds.resources:
            ds.resources[eid] = Resource(
                enterprise_id=eid,
                name=eid,
                role="",
                level="",
                country="",
                lcr=0.0,
                status="Active",
                start_date="",
                end_date="",
                ru_id=ru_id,
            )
        else:
            if ru_id and not ds.resources[eid].ru_id:
                ds.resources[eid].ru_id = ru_id

        if ru_id and ru_id not in ds.resources[eid].ru_ids:
            ds.resources[eid].ru_ids.append(ru_id)

        res = ds.resources[eid]
        for month, col_num in month_cols.items():
            val = _safe_float(ws.cell(row=row, column=col_num).value)
            if val:
                res.monthly_hours[month] = res.monthly_hours.get(month, 0) + val

        for month, col_num in cost_cols.items():
            val = _safe_float(ws.cell(row=row, column=col_num).value)
            if val:
                res.monthly_cost[month] = res.monthly_cost.get(month, 0) + val


def _parse_changes(ws, ds: DataStore):
    headers = [_safe_str(ws.cell(row=1, column=c).value) for c in range(1, ws.max_column + 1)]

    def fc(names):
        for name in names:
            for i, h in enumerate(headers):
                if h.lower() == name.lower():
                    return i + 1
        return None

    col_id = fc(["Change ID", "ID"])
    col_ru = fc(["RU ID"])
    col_desc = fc(["Description"])
    col_impact = fc(["Cost Impact", "Impact"])
    col_date = fc(["Approved Date", "Date"])

    for row in range(2, ws.max_row + 1):
        change_id = _safe_str(ws.cell(row=row, column=col_id).value) if col_id else ""
        if not change_id:
            continue
        ds.changes.append({
            "id": change_id,
            "ru_id": _safe_str(ws.cell(row=row, column=col_ru).value) if col_ru else "",
            "description": _safe_str(ws.cell(row=row, column=col_desc).value) if col_desc else "",
            "cost_impact": _safe_float(ws.cell(row=row, column=col_impact).value) if col_impact else 0.0,
            "approved_date": _safe_str(ws.cell(row=row, column=col_date).value) if col_date else "",
        })


def _parse_ru_sheet(ws, ru_id: str, ds: DataStore):
    """Parse an individual RU sheet."""
    # Read header block rows 1–15
    def cell_b(row):
        return ws.cell(row=row, column=2).value

    def safe_cell_b(row):
        return _safe_str(ws.cell(row=row, column=2).value)

    ru_name = safe_cell_b(2)
    phase = safe_cell_b(3)
    pm = safe_cell_b(4)
    total_budget = _safe_float(cell_b(5))
    total_forecast = _safe_float(cell_b(6))
    total_variance = _safe_float(cell_b(7))

    # FY data
    fy_data = {}
    fy_rows = [
        (8, 9, 10),   # FY1
        (11, 12, 13), # FY2
        (14, 15, None), # FY3
    ]
    for i, (br, ar, fr) in enumerate(fy_rows):
        label_raw = _safe_str(ws.cell(row=br, column=1).value)
        fy_label = ""
        if "FY" in label_raw.upper():
            # Extract FYxxxx
            import re
            m = re.search(r"FY\d{4}", label_raw, re.IGNORECASE)
            if m:
                fy_label = m.group(0).upper()
        if not fy_label:
            continue
        budget = _safe_float(cell_b(br))
        actuals = _safe_float(cell_b(ar))
        forecast = _safe_float(cell_b(fr)) if fr else 0.0
        variance = budget - (actuals + forecast)
        fy_data[fy_label] = {
            "budget": budget,
            "actuals": actuals,
            "forecast": forecast,
            "variance": variance,
        }

    # Find Enterprise ID header row (row 17 in generated sheet)
    res_header_row = None
    for row in range(15, min(30, ws.max_row + 1)):
        val = _safe_str(ws.cell(row=row, column=1).value)
        if val.lower() == "enterprise id":
            res_header_row = row
            break

    resources_eids = []
    monthly_summary = []

    if res_header_row:
        # Find month columns in resource header
        res_month_cols = {}
        for c in range(1, ws.max_column + 1):
            h = _safe_str(ws.cell(row=res_header_row, column=c).value)
            if _is_month_col(h):
                res_month_cols[h] = c

        # Read resource rows until blank or "Month"
        row = res_header_row + 1
        while row <= ws.max_row:
            eid = _safe_str(ws.cell(row=row, column=1).value)
            if not eid:
                row += 1
                continue
            if eid.lower() == "month":
                break

            resources_eids.append(eid)

            # Update resource ru_id if known
            if eid in ds.resources and not ds.resources[eid].ru_id:
                ds.resources[eid].ru_id = ru_id
            if eid in ds.resources and ru_id and ru_id not in ds.resources[eid].ru_ids:
                ds.resources[eid].ru_ids.append(ru_id)

            # Read hours
            if eid in ds.resources:
                res_obj = ds.resources[eid]
                for month, col_num in res_month_cols.items():
                    val = _safe_float(ws.cell(row=row, column=col_num).value)
                    if val and month not in res_obj.monthly_hours:
                        res_obj.monthly_hours[month] = val
                        if res_obj.lcr:
                            res_obj.monthly_cost[month] = round(val * res_obj.lcr, 2)

            row += 1

        # Find "Month" header row for monthly summary
        summary_header_row = None
        for r in range(row, min(row + 10, ws.max_row + 1)):
            val = _safe_str(ws.cell(row=r, column=1).value)
            if val.lower() == "month":
                summary_header_row = r
                break

        if summary_header_row:
            for r in range(summary_header_row + 1, ws.max_row + 1):
                month = _safe_str(ws.cell(row=r, column=1).value)
                if not _is_month_col(month):
                    if not month:
                        continue
                    break
                baseline = _safe_float(ws.cell(row=r, column=2).value)
                eac = _safe_float(ws.cell(row=r, column=3).value)
                actuals = _safe_float(ws.cell(row=r, column=4).value)
                variance = _safe_float(ws.cell(row=r, column=5).value)
                monthly_summary.append(MonthlySummary(
                    month=month,
                    baseline=baseline,
                    eac=eac,
                    actuals=actuals,
                    variance=variance,
                ))

    # total_actuals from monthly summary or baseline
    total_actuals = sum(ms.actuals for ms in monthly_summary)

    ru_detail = RUDetail(
        ru_id=ru_id,
        name=ru_name,
        phase=phase,
        pm=pm,
        total_budget=total_budget,
        total_forecast=total_forecast,
        total_actuals=total_actuals,
        variance=total_variance,
        fy_data=fy_data,
        monthly_summary=monthly_summary,
        resources=resources_eids,
    )
    ds.ru_details[ru_id] = ru_detail
    if ru_id not in ds.ru_ids:
        ds.ru_ids.append(ru_id)


# ---------------------------------------------------------------------------
# Main loader
# ---------------------------------------------------------------------------

def load_workbook(path: str) -> DataStore:
    """Load Excel workbook into DataStore. Thread-safe."""
    global store

    abs_path = os.path.abspath(path)
    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"Workbook not found: {abs_path}")

    with _load_lock:
        ds = DataStore()
        ds.file_path = abs_path
        ds.current_file = os.path.basename(abs_path)
        ds.last_modified = os.path.getmtime(abs_path)

        try:
            wb = openpyxl.load_workbook(abs_path, read_only=False, data_only=True)
        except Exception as e:
            raise RuntimeError(f"Failed to open workbook: {e}")

        sheet_names = wb.sheetnames

        # Parse sheets in order
        if "Summary" in sheet_names:
            try:
                _parse_summary(wb["Summary"], ds)
            except Exception:
                pass

        if "Baseline" in sheet_names:
            try:
                _parse_baseline(wb["Baseline"], ds)
            except Exception:
                pass

        if "Resource Roster" in sheet_names:
            try:
                _parse_resource_roster(wb["Resource Roster"], ds)
            except Exception:
                pass

        if "Actual Payroll" in sheet_names:
            try:
                _parse_actual_payroll(wb["Actual Payroll"], ds)
            except Exception:
                pass

        if "Approved Changes" in sheet_names:
            try:
                _parse_changes(wb["Approved Changes"], ds)
            except Exception:
                pass

        # Parse RU sheets
        ru_sheet_names = [s for s in sheet_names if s not in
                          ("Summary", "Baseline", "Resource Roster", "Actual Payroll", "Approved Changes")]
        for sheet_name in ru_sheet_names:
            # Determine ru_id: use sheet name if it looks like RU###
            ru_id = sheet_name
            try:
                _parse_ru_sheet(wb[sheet_name], ru_id, ds)
            except Exception:
                pass

        # Make sure month_cols is populated (from baseline if not already)
        if not ds.month_cols:
            all_months = set()
            for ru_months in ds.baseline.values():
                all_months.update(ru_months.keys())
            ds.month_cols = sorted(all_months)

        # Assign ru_id to resources without one (from RU sheet membership)
        for ru_id, ru_detail in ds.ru_details.items():
            for eid in ru_detail.resources:
                if eid in ds.resources and not ds.resources[eid].ru_id:
                    ds.resources[eid].ru_id = ru_id
                if eid in ds.resources and ru_id and ru_id not in ds.resources[eid].ru_ids:
                    ds.resources[eid].ru_ids.append(ru_id)

        # Replace global store
        store.file_path = ds.file_path
        store.ru_ids = ds.ru_ids
        store.ru_details = ds.ru_details
        store.resources = ds.resources
        store.baseline = ds.baseline
        store.changes = ds.changes
        store.month_cols = ds.month_cols
        store.current_file = ds.current_file
        store.last_modified = ds.last_modified

        return store


def get_store() -> DataStore:
    """Get the current DataStore, auto-loading if empty."""
    global store
    if not store.ru_ids:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        for rel_path in DEFAULT_FILE_PATHS:
            abs_path = os.path.join(base_dir, rel_path)
            if os.path.exists(abs_path):
                try:
                    load_workbook(abs_path)
                    break
                except Exception:
                    continue
        # If still empty, try to generate
        if not store.ru_ids:
            try:
                from seed_sample_data import generate_workbook
                path = generate_workbook()
                load_workbook(path)
            except Exception:
                pass
    return store


def reload() -> DataStore:
    """Force reload from disk."""
    global store
    if store.file_path and os.path.exists(store.file_path):
        return load_workbook(store.file_path)
    return get_store()
