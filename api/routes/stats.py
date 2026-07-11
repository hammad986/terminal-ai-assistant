"""
api/routes/stats.py

GET /stats — Database statistics summary.
"""

from fastapi import APIRouter, Depends
from sqlmodel import Session

from api.dependencies import get_db, get_current_user_flexible
from database.models import User
from api.schemas.responses import StatsResponse
from database import repository
from database.utils import get_db_size

router = APIRouter(prefix="/api/v1/stats", tags=["Stats"])


@router.get(
    "",
    response_model=StatsResponse,
    summary="Get database statistics",
    description="Returns aggregate statistics about sessions, messages, and incidents.",
)
def get_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user_flexible)) -> StatsResponse:
    stats = repository.get_db_stats(db)
    db_info = get_db_size()

    return StatsResponse(
        total_sessions=stats["total_sessions"],
        total_messages=stats["total_messages"],
        total_incidents=stats["total_incidents"],
        oldest_session=stats["oldest_session"],
        latest_session=stats["latest_session"],
        db_size=db_info["human"],
    )
