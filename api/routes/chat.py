"""
api/routes/chat.py

POST /chat — Send a message and receive an AI response.

The route is a thin wrapper: it validates input, calls chat_service.process_chat(),
and serialises the ChatResult into a ChatResponse.
All business logic (detection, incident logging, LLM call) lives in chat_service.py.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from api.dependencies import get_db, get_current_user_flexible
from database.models import User
from api.schemas.requests import ChatRequest
from api.schemas.responses import ChatResponse
from chat_service import process_chat
from utils import generate_session_id
from logger import logger

router = APIRouter(prefix="/api/v1", tags=["Chat"])


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Send a message",
    description=(
        "Send a message to the AI assistant and receive a reply. "
        "If no session_id is provided, a new session is created automatically. "
        "The response includes the risk classification, processing time, "
        "LLM provider, and the session's auto-generated title."
    ),
)
def chat(request: ChatRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user_flexible)) -> ChatResponse:
    # Determine session — generate a new one if the caller didn't supply one
    session_id = request.session_id or generate_session_id()

    try:
        result = process_chat(db=db, session_id=session_id, message=request.message)
    except Exception as error:
        logger.exception("ChatRoute | unexpected error for session=%s: %s", session_id, error)
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while processing your message.",
        )

    return ChatResponse(
        session_id=result.session_id,
        message=result.message,
        reply=result.reply,
        category=result.category,
        confidence=result.confidence,
        processing_time_ms=result.processing_time_ms,
        provider=result.provider,
        session_title=result.session_title,
    )
