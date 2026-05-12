"""
services/commentary_store.py — File-based commentary with cross-platform file locking.
"""
from __future__ import annotations

import json
import os
import sys
import uuid
from datetime import datetime
from typing import List, Optional

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_DATA_DIR = os.path.join(_BASE_DIR, "..", "data")
_COMMENTARY_FILE = os.path.join(_DATA_DIR, "commentary.json")


# ---------------------------------------------------------------------------
# File locking (cross-platform)
# ---------------------------------------------------------------------------

import threading
_WRITE_LOCK = threading.Lock()


class _FileLock:
    """
    Cross-platform file lock using a threading.Lock for in-process safety
    plus an optional OS-level lock where available.
    """

    def __init__(self, path: str):
        self.path = path + ".lock"
        self._fh = None

    def __enter__(self):
        _WRITE_LOCK.acquire()
        try:
            self._fh = open(self.path, "w")
            if sys.platform != "win32":
                import fcntl
                try:
                    fcntl.flock(self._fh, fcntl.LOCK_EX)
                except Exception:
                    pass
        except Exception:
            pass
        return self

    def __exit__(self, *args):
        if self._fh:
            if sys.platform != "win32":
                import fcntl
                try:
                    fcntl.flock(self._fh, fcntl.LOCK_UN)
                except Exception:
                    pass
            try:
                self._fh.close()
            except Exception:
                pass
            try:
                os.remove(self.path)
            except OSError:
                pass
        try:
            _WRITE_LOCK.release()
        except RuntimeError:
            pass


def _read_file() -> list:
    if not os.path.exists(_COMMENTARY_FILE):
        return []
    try:
        with open(_COMMENTARY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _write_file(data: list):
    os.makedirs(_DATA_DIR, exist_ok=True)
    tmp = _COMMENTARY_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    if os.path.exists(_COMMENTARY_FILE):
        os.replace(tmp, _COMMENTARY_FILE)
    else:
        os.rename(tmp, _COMMENTARY_FILE)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_comments(ru_id: str, month: str) -> List[dict]:
    """Return all comments for a given RU + month."""
    data = _read_file()
    return [
        c for c in data
        if c.get("ru_id") == ru_id and c.get("month") == month
    ]


def save_comment(ru_id: str, month: str, author: str, text: str) -> dict:
    """Save a new top-level comment."""
    with _FileLock(_COMMENTARY_FILE):
        data = _read_file()
        comment = {
            "id": str(uuid.uuid4()),
            "ru_id": ru_id,
            "month": month,
            "author": author,
            "text": text,
            "timestamp": datetime.utcnow().isoformat(),
            "replies": [],
        }
        data.append(comment)
        _write_file(data)
    return comment


def add_reply(comment_id: str, author: str, text: str) -> Optional[dict]:
    """Add a reply to an existing comment."""
    with _FileLock(_COMMENTARY_FILE):
        data = _read_file()
        reply = None
        for comment in data:
            if comment.get("id") == comment_id:
                reply = {
                    "id": str(uuid.uuid4()),
                    "author": author,
                    "text": text,
                    "timestamp": datetime.utcnow().isoformat(),
                }
                comment.setdefault("replies", []).append(reply)
                break
        if reply:
            _write_file(data)
    return reply
