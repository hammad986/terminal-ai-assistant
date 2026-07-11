"""
migrate_json_to_db.py

One-time migration script: imports existing JSON data into SQLite.

What it migrates:
  1. chat_memory/*.json  -> sessions + messages tables
  2. incident_logs/crises_detection.json -> incidents table

Safety guarantees:
  - Idempotent: running this script multiple times will NOT create duplicates.
  - JSON files are never deleted or modified.
  - Invalid or corrupted JSON files are skipped with a warning.

Usage:
    python migrate_json_to_db.py

"""

import json
import os
import sys
from datetime import datetime

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.database import init_db, get_session
from database import repository
from logger import logger


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
CHAT_MEMORY_DIR = "chat_memory"
INCIDENT_FILE = os.path.join("incident_logs", "crises_detection.json")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _derive_session_id(filename: str) -> str:
    """
    Derive a stable session_id from the JSON filename.

    Example:
        session_20260703_110820.json  ->  session_20260703_110820
    """
    return os.path.splitext(filename)[0]  # strip .json


def _load_json_file(filepath: str) -> list | None:
    """
    Safely load a JSON file.
    Returns the parsed list or None if the file is missing or corrupt.
    """
    if not os.path.exists(filepath):
        return None
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        logger.warning("Migration | Expected list in %s, got %s — skipping.", filepath, type(data).__name__)
        return None
    except json.JSONDecodeError as error:
        logger.warning("Migration | JSON decode error in %s: %s — skipping.", filepath, error)
        return None


# ---------------------------------------------------------------------------
# Migrate chat sessions
# ---------------------------------------------------------------------------
def migrate_sessions() -> dict:
    """
    Import all chat_memory/*.json files into the sessions + messages tables.

    Returns a summary dict.
    """
    summary = {
        "files_found": 0,
        "sessions_created": 0,
        "sessions_skipped": 0,
        "messages_inserted": 0,
        "files_skipped": 0,
    }

    if not os.path.exists(CHAT_MEMORY_DIR):
        print(f"  [WARN] '{CHAT_MEMORY_DIR}' directory not found — skipping session migration.")
        return summary

    json_files = sorted(
        f for f in os.listdir(CHAT_MEMORY_DIR) if f.endswith(".json")
    )
    summary["files_found"] = len(json_files)

    for filename in json_files:
        filepath = os.path.join(CHAT_MEMORY_DIR, filename)
        session_id = _derive_session_id(filename)

        messages = _load_json_file(filepath)
        if messages is None:
            summary["files_skipped"] += 1
            print(f"  [SKIP] {filename} — could not load JSON.")
            continue

        with get_session() as db:
            # Check if session already exists (idempotency)
            existing = repository.get_session_by_id(db, session_id)
            if existing:
                summary["sessions_skipped"] += 1
                print(f"  [SKIP] {filename} — session already in DB.")
                continue

            # Create the session
            repository.create_session(db, session_id)
            summary["sessions_created"] += 1

            # Insert all messages
            inserted = 0
            for msg in messages:
                role = msg.get("role", "").strip()
                content = msg.get("content", "").strip()

                if not role or not content:
                    continue  # skip malformed messages

                if role not in ("user", "assistant"):
                    logger.warning(
                        "Migration | Unknown role '%s' in %s — skipping message.",
                        role, filename,
                    )
                    continue

                repository.add_message(db, session_id, role, content)
                inserted += 1

            summary["messages_inserted"] += inserted
            print(f"  [OK]   {filename} -> session '{session_id}' | {inserted} messages")

    return summary


# ---------------------------------------------------------------------------
# Migrate incidents
# ---------------------------------------------------------------------------
def migrate_incidents() -> dict:
    """
    Import incident_logs/crises_detection.json into the incidents table.

    Returns a summary dict.
    """
    summary = {
        "file_found": False,
        "incidents_inserted": 0,
        "incidents_skipped": 0,
        "records_invalid": 0,
    }

    incidents_data = _load_json_file(INCIDENT_FILE)
    if incidents_data is None:
        print(f"  [WARN] '{INCIDENT_FILE}' not found or unreadable — skipping incident migration.")
        return summary

    summary["file_found"] = True

    with get_session() as db:
        for record in incidents_data:
            # Validate required fields
            required = ("timestamp", "category", "confidence", "reason", "message")
            if not all(k in record for k in required):
                summary["records_invalid"] += 1
                logger.warning("Migration | Skipping invalid incident record: %s", record)
                continue

            # Parse timestamp
            try:
                ts = datetime.fromisoformat(record["timestamp"])
            except (ValueError, TypeError):
                ts = datetime.now()
                logger.warning(
                    "Migration | Could not parse timestamp '%s', using now().",
                    record.get("timestamp"),
                )

            msg = record["message"]

            # Idempotency check — skip if exact same timestamp+message exists
            if repository.incident_exists(db, ts, msg):
                summary["incidents_skipped"] += 1
                continue

            repository.create_incident(
                db=db,
                name=record.get("name", "Unknown"),
                timestamp=ts,
                category=record["category"],
                confidence=float(record["confidence"]),
                reason=record["reason"],
                message=msg,
            )
            summary["incidents_inserted"] += 1

    print(
        f"  [OK]   {INCIDENT_FILE} -> "
        f"{summary['incidents_inserted']} inserted, "
        f"{summary['incidents_skipped']} skipped (already exist)"
    )
    return summary


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    print()
    print("=" * 60)
    print("  JSON -> SQLite Migration")
    print("=" * 60)

    # Ensure DB tables exist before inserting
    print("\n[1/3] Initialising database...")
    init_db()
    print("      Database ready.")

    # Migrate sessions + messages
    print(f"\n[2/3] Migrating chat sessions from '{CHAT_MEMORY_DIR}/'...")
    session_summary = migrate_sessions()

    # Migrate incidents
    print(f"\n[3/3] Migrating incidents from '{INCIDENT_FILE}'...")
    incident_summary = migrate_incidents()

    # Print summary
    print()
    print("=" * 60)
    print("  Migration Summary")
    print("=" * 60)
    print(f"  Chat sessions")
    print(f"    Files found       : {session_summary['files_found']}")
    print(f"    Sessions created  : {session_summary['sessions_created']}")
    print(f"    Sessions skipped  : {session_summary['sessions_skipped']} (already in DB)")
    print(f"    Messages inserted : {session_summary['messages_inserted']}")
    print(f"    Files skipped     : {session_summary['files_skipped']} (invalid JSON)")
    print()
    print(f"  Incidents")
    print(f"    File found        : {incident_summary['file_found']}")
    print(f"    Inserted          : {incident_summary['incidents_inserted']}")
    print(f"    Skipped           : {incident_summary['incidents_skipped']} (already in DB)")
    print(f"    Invalid records   : {incident_summary['records_invalid']}")
    print()
    print("  JSON files have NOT been deleted.")
    print("  You may archive or remove them manually when ready.")
    print("=" * 60)


if __name__ == "__main__":
    main()
