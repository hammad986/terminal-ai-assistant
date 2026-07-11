"""
api/routes/backup.py

POST /backup — Create a timestamped database backup.
POST /check  — Run SQLite PRAGMA integrity_check.
"""

import os

from fastapi import APIRouter, HTTPException, Depends
from api.schemas.requests import BackupRequest

from api.dependencies import get_current_user
from database.models import User
from api.schemas.responses import BackupResponse, CheckResponse
from database.utils import backup_database, integrity_check, get_db_size
from logger import logger

router = APIRouter(prefix="/api/v1", tags=["Maintenance"])


@router.post(
    "/backup",
    response_model=BackupResponse,
    summary="Back up the database",
    description=(
        "Copies the current SQLite database file to a timestamped backup "
        "in the specified directory. Defaults to './backups/'."
    ),
)
def create_backup(request: BackupRequest, current_user: User = Depends(get_current_user)) -> BackupResponse:
    try:
        path = backup_database(backup_dir=request.backup_dir)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        logger.exception("BackupRoute | failed: %s", error)
        raise HTTPException(status_code=500, detail="Backup failed. Check server logs.")

    size_human = get_db_size()["human"]
    return BackupResponse(path=os.path.abspath(path), size_human=size_human)


@router.post(
    "/check",
    response_model=CheckResponse,
    summary="Integrity check",
    description=(
        "Runs SQLite PRAGMA integrity_check against the live database. "
        "Returns 'ok' when the database is healthy, or lists any issues found."
    ),
)
def run_integrity_check(current_user: User = Depends(get_current_user)) -> CheckResponse:
    result = integrity_check()
    return CheckResponse(status=result["status"], findings=result["findings"])
