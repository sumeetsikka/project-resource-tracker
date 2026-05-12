"""
services/scenario_store.py — File-based scenario persistence.
"""
from __future__ import annotations

import json
import os
import sys
import uuid
from datetime import datetime
from typing import Optional, List

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_DATA_DIR = os.path.join(_BASE_DIR, "..", "data")
_SCENARIOS_FILE = os.path.join(_DATA_DIR, "scenarios.json")


def _read_file() -> list:
    if not os.path.exists(_SCENARIOS_FILE):
        return []
    try:
        with open(_SCENARIOS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _write_file(data: list):
    os.makedirs(_DATA_DIR, exist_ok=True)
    tmp = _SCENARIOS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    # Atomic replace
    if os.path.exists(_SCENARIOS_FILE):
        os.replace(tmp, _SCENARIOS_FILE)
    else:
        os.rename(tmp, _SCENARIOS_FILE)


def save_scenario(scenario: dict) -> dict:
    """Save a new scenario. Adds id and created_at if missing."""
    data = _read_file()
    if "id" not in scenario or not scenario["id"]:
        scenario["id"] = str(uuid.uuid4())
    scenario["created_at"] = datetime.utcnow().isoformat()
    data.append(scenario)
    _write_file(data)
    return scenario


def get_scenarios() -> List[dict]:
    return _read_file()


def get_scenario(scenario_id: str) -> Optional[dict]:
    for s in _read_file():
        if s.get("id") == scenario_id:
            return s
    return None


def delete_scenario(scenario_id: str) -> bool:
    data = _read_file()
    new_data = [s for s in data if s.get("id") != scenario_id]
    if len(new_data) == len(data):
        return False
    _write_file(new_data)
    return True
