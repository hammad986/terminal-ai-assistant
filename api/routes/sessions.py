"""
api/routes/sessions.py

GET    /sessions                — list all sessions
GET    /sessions/{session_id}   — get one session with message count
DELETE /sessions/{session_id}   — delete session and all its messages
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from api.dependencies import get_db, get_current_user, get_current_user_flexible
from database.models import User
from api.schemas.responses import SessionListResponse, SessionSummary, DeleteResponse
from database import repository

router = APIRouter(prefix="/api/v1/sessions", tags=["Sessions"])


def _to_summary(db: Session, s) -> SessionSummary:
    """Map a Session ORM row to a SessionSummary schema."""
    msg_count = repository.count_messages(db, s.session_id)
    return SessionSummary(
        session_id=s.session_id,
        title=s.title,
        created_at=s.created_at,
        updated_at=s.updated_at,
        last_accessed_at=s.last_accessed_at,
        message_count=msg_count,
    )


@router.get(
    "",
    response_model=SessionListResponse,
    summary="List all sessions",
    description=(
        "Returns all chat sessions ordered by most recently accessed first. "
        "Includes message count and auto-generated title for each session."
    ),
)
def list_sessions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user_flexible)) -> SessionListResponse:
    sessions = repository.list_sessions(db)
    summaries = [_to_summary(db, s) for s in sessions]
    return SessionListResponse(sessions=summaries, total=len(summaries))


@router.get(
    "/{session_id}",
    response_model=SessionSummary,
    summary="Get a session",
    description="Returns details for a single session including its title and message count.",
)
def get_session(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user_flexible)) -> SessionSummary:
    session = repository.get_session_by_id(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return _to_summary(db, session)


@router.delete(
    "/{session_id}",
    response_model=DeleteResponse,
    summary="Delete a session",
    description=(
        "Permanently deletes a session and all its messages. "
        "This action cannot be undone."
    ),
)
def delete_session(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user_flexible)) -> DeleteResponse:
    deleted = repository.delete_session(db, session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return DeleteResponse(deleted=True, session_id=session_id)
