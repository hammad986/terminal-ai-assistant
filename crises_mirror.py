"""
crises_mirror.py

Secondary JSON mirror for crisis incidents.

SQLite is the PRIMARY source of truth.
This module writes a human-readable JSON copy of every non-SAFE incident
to crises_store/crises_detection.json for quick manual inspection.

Rules:
  - crises_store/ is created automatically if it does not exist.
  - crises_detection.json is created automatically if it does not exist.
  - Incidents are appended — never overwritten.
  - Only non-SAFE incidents are written (LOW_RISK / MEDIUM_RISK / HIGH_RISK).
  - No new dependencies — only json, pathlib, os from the standard library.
  - Failures are logged as warnings but never raise — SQLite is the source of truth.
"""

import json
import os
from datetime import datetime
from pathlib import Path

from logger import logger


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
CRISES_DIR  = BASE_DIR / "crises_store"
CRISES_FILE = CRISES_DIR / "crises_detection.json"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def append_incident(
    *,
    timestamp: datetime,
    session_id: str,
    username: str,
    category: str,
    confidence: float,
    reason: str,
    message: str,
) -> None:
    """
    Append one crisis incident to crises_store/crises_detection.json.

    Parameters
    ----------
    timestamp  : datetime the incident occurred
    session_id : the chat session that triggered the incident
    username   : name extracted from the conversation (or "Unknown")
    category   : LOW_RISK / MEDIUM_RISK / HIGH_RISK
    confidence : classifier confidence score (0.0 – 1.0)
    reason     : short text explaining why the message was flagged
    message    : the raw user message that was flagged
    """
    try:
        _ensure_store()

        # Load existing data (or start fresh)
        incidents = _load()

        # Build the new record
        record = {
            "timestamp":  timestamp.isoformat(),
            "session_id": session_id,
            "username":   username,
            "category":   category,
            "confidence": confidence,
            "reason":     reason,
            "message":    message,
        }

        incidents.append(record)

        # Write back with pretty formatting
        CRISES_FILE.write_text(
            json.dumps(incidents, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        logger.info("CrisesMirror | incident appended to %s", CRISES_FILE)

    except Exception as exc:  # pragma: no cover
        # Never crash the chat flow — SQLite already has the data
        logger.warning("CrisesMirror | failed to write JSON mirror: %s", exc)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _ensure_store() -> None:
    """Create crises_store/ and crises_detection.json if they do not exist."""
    if not CRISES_DIR.exists():
        CRISES_DIR.mkdir(parents=True, exist_ok=True)
        logger.info("CrisesMirror | created directory %s", CRISES_DIR)

    if not CRISES_FILE.exists():
        CRISES_FILE.write_text("[]", encoding="utf-8")
        logger.info("CrisesMirror | created file %s", CRISES_FILE)


def _load() -> list:
    """Load the existing JSON array from disk, or return an empty list."""
    try:
        text = CRISES_FILE.read_text(encoding="utf-8").strip()
        if not text:
            return []
        return json.loads(text)
    except (json.JSONDecodeError, OSError):
        logger.warning(
            "CrisesMirror | %s was unreadable — starting fresh list", CRISES_FILE
        )
        return []
