"""
api/routes/history.py

GET /history/{session_id} — Full ordered message history for a session.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from api.dependencies import get_db, get_current_user, get_current_user_flexible
from database.models import User
from api.schemas.responses import HistoryResponse, MessageOut
from database import repository

router = APIRouter(prefix="/api/v1/history", tags=["History"])


@router.get(
    "/{session_id}",
    response_model=HistoryResponse,
    summary="Get conversation history",
    description=(
        "Returns all messages for a session in deterministic order "
        "(by message_index). Includes role, content, and creation timestamp."
    ),
)
def get_history(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user_flexible)) -> HistoryResponse:
    session = repository.get_session_by_id(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    messages = repository.get_messages(db, session_id)

    message_out = [
        MessageOut(
            role=m.role,
            content=m.content,
            message_index=m.message_index,
            created_at=m.created_at,
        )
        for m in messages
    ]

    return HistoryResponse(
        session_id=session_id,
        messages=message_out,
        total=len(message_out),
    )
