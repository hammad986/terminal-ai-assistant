"""
database/utils.py

SQLite-specific database utility functions.

Includes:
  health_check()      — verify the DB file is reachable and tables exist
  backup_database()   — copy the DB file to a backup path
  restore_database()  — replace the DB file from a backup
  vacuum_database()   — run VACUUM to reclaim space and defragment
  integrity_check()   — run SQLite PRAGMA integrity_check
  get_db_size()       — return DB file size in human-readable form

All functions are standalone — no classes, no state, no magic.
All errors are logged and re-raised so the caller can decide how to respond.
"""

import os
import shutil
from datetime import datetime

from sqlmodel import text

from database.database import engine
from config import DATABASE_URL
from logger import logger


# ---------------------------------------------------------------------------
# Internal: resolve the filesystem path of the SQLite file
# ---------------------------------------------------------------------------
def _db_filepath() -> str:
    """
    Extract the file path from DATABASE_URL.

    sqlite:///assistant.db  -> assistant.db  (relative, resolved to cwd)
    sqlite:////abs/path.db  -> /abs/path.db  (absolute)
    """
    # Strip the driver prefix
    path = DATABASE_URL.replace("sqlite:///", "").replace("sqlite://", "")
    return os.path.abspath(path)


# ---------------------------------------------------------------------------
# health_check
# ---------------------------------------------------------------------------
def health_check() -> dict:
    """
    Verify the database is reachable and the three core tables exist.

    Returns
    -------
    dict
        {
          "status": "ok" | "error",
          "db_path": str,
          "file_exists": bool,
          "tables": list[str],
          "message": str
        }
    """
    db_path = _db_filepath()
    result = {
        "status": "error",
        "db_path": db_path,
        "file_exists": os.path.exists(db_path),
        "tables": [],
        "message": "",
    }

    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            ).fetchall()
            result["tables"] = [r[0] for r in rows]

        expected = {"sessions", "messages", "incidents"}
        missing = expected - set(result["tables"])

        if missing:
            result["message"] = f"Missing tables: {', '.join(missing)}"
            logger.warning("DB health_check | missing tables: %s", missing)
        else:
            result["status"] = "ok"
            result["message"] = "All tables present. Database is healthy."
            logger.info("DB health_check | OK")

    except Exception as error:
        result["message"] = f"Connection failed: {error}"
        logger.exception("DB health_check | failed: %s", error)

    return result


# ---------------------------------------------------------------------------
# backup_database
# ---------------------------------------------------------------------------
def backup_database(backup_dir: str = "backups") -> str:
    """
    Copy the SQLite database file to a timestamped backup.

    Parameters
    ----------
    backup_dir : str
        Directory to store backups (created if it doesn't exist).

    Returns
    -------
    str
        Full path to the backup file created.

    Raises
    ------
    FileNotFoundError
        If the source database file does not exist.
    """
    db_path = _db_filepath()

    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database file not found: {db_path}")

    from pathlib import Path
    base_dir = Path(__file__).resolve().parent.parent
    b_dir = base_dir / backup_dir
    b_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"assistant_backup_{timestamp}.db"
    backup_path = b_dir / backup_filename

    shutil.copy2(db_path, str(backup_path))

    size_kb = backup_path.stat().st_size / 1024
    logger.info(
        "DB backup | created '%s' (%.1f KB)",
        str(backup_path),
        size_kb,
    )
    return str(backup_path)


# ---------------------------------------------------------------------------
# restore_database
# ---------------------------------------------------------------------------
def restore_database(backup_path: str) -> None:
    """
    Replace the current database with a backup file.

    Parameters
    ----------
    backup_path : str
        Path to the backup file to restore from.

    Raises
    ------
    FileNotFoundError
        If the backup file does not exist.

    Warning
    -------
    This replaces the live database. The application must be restarted
    after a restore for SQLModel to pick up the restored data cleanly.
    """
    if not os.path.exists(backup_path):
        raise FileNotFoundError(f"Backup file not found: {backup_path}")

    db_path = _db_filepath()

    # Dispose engine connections so the file is not locked
    engine.dispose()

    shutil.copy2(backup_path, db_path)
    logger.info("DB restore | restored from '%s' to '%s'", backup_path, db_path)


# ---------------------------------------------------------------------------
# vacuum_database
# ---------------------------------------------------------------------------
def vacuum_database() -> None:
    """
    Run SQLite VACUUM to reclaim deleted space and defragment the DB file.

    Safe to run at any time. Can significantly reduce file size after
    many deletes.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("VACUUM"))
        logger.info("DB vacuum | completed successfully.")
    except Exception as error:
        logger.exception("DB vacuum | failed: %s", error)
        raise


# ---------------------------------------------------------------------------
# integrity_check
# ---------------------------------------------------------------------------
def integrity_check() -> dict:
    """
    Run SQLite PRAGMA integrity_check.

    Returns
    -------
    dict
        {
          "status": "ok" | "error",
          "findings": list[str]
        }
    """
    result = {"status": "error", "findings": []}

    try:
        with engine.connect() as conn:
            rows = conn.execute(text("PRAGMA integrity_check")).fetchall()
            findings = [r[0] for r in rows]
            result["findings"] = findings

            if findings == ["ok"]:
                result["status"] = "ok"
                logger.info("DB integrity_check | OK")
            else:
                result["status"] = "error"
                logger.warning("DB integrity_check | issues found: %s", findings)

    except Exception as error:
        result["findings"] = [str(error)]
        logger.exception("DB integrity_check | failed: %s", error)

    return result


# ---------------------------------------------------------------------------
# get_db_size
# ---------------------------------------------------------------------------
def get_db_size() -> dict:
    """
    Return the size of the SQLite database file.

    Returns
    -------
    dict
        {
          "path": str,
          "exists": bool,
          "bytes": int,
          "kb": float,
          "mb": float,
          "human": str   — e.g. "40.0 KB"
        }
    """
    db_path = _db_filepath()
    exists = os.path.exists(db_path)
    size_bytes = os.path.getsize(db_path) if exists else 0
    size_kb = size_bytes / 1024
    size_mb = size_kb / 1024

    if size_mb >= 1:
        human = f"{size_mb:.2f} MB"
    elif size_kb >= 1:
        human = f"{size_kb:.1f} KB"
    else:
        human = f"{size_bytes} bytes"

    return {
        "path": db_path,
        "exists": exists,
        "bytes": size_bytes,
        "kb": round(size_kb, 2),
        "mb": round(size_mb, 4),
        "human": human,
    }
