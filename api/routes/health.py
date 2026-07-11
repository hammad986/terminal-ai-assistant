"""
api/routes/health.py

GET /health  — Extended health report including DB status, size, version, uptime.
GET /version — Application name, version, and LLM provider.
"""

from fastapi import APIRouter

from api.schemas.responses import HealthResponse, VersionResponse
from api.state import APP_START_TIME
from config import APP_NAME, APP_VERSION, MODEL_NAME
from database.utils import health_check, get_db_size

router = APIRouter(prefix="/api/v1", tags=["Health"])


def _format_uptime(seconds: float) -> str:
    """Convert elapsed seconds into a human-readable string like '2h 15m 30s'."""
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    parts = []
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    return " ".join(parts)


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description=(
        "Returns database connectivity status, file size, application version, "
        "and how long the API server has been running."
    ),
)
def get_health() -> HealthResponse:
    hc = health_check()
    db_info = get_db_size()

    uptime_seconds = (
        __import__("datetime").datetime.now() - APP_START_TIME
    ).total_seconds()

    overall_status = "ok" if hc["status"] == "ok" else "error"

    return HealthResponse(
        status=overall_status,
        db_status=hc["status"],
        db_path=hc["db_path"],
        db_size=db_info["human"],
        tables=hc["tables"],
        app_name=APP_NAME,
        app_version=APP_VERSION,
        uptime_seconds=round(uptime_seconds, 1),
        uptime_human=_format_uptime(uptime_seconds),
        message=hc["message"],
    )


@router.get(
    "/version",
    response_model=VersionResponse,
    summary="Application version",
    description="Returns the application name, version string, and the LLM provider/model in use.",
)
def get_version() -> VersionResponse:
    return VersionResponse(
        name=APP_NAME,
        version=APP_VERSION,
        provider=MODEL_NAME,
    )
