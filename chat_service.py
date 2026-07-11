"""
chat_service.py

Shared chat workflow used by BOTH the CLI and the FastAPI layer.

Business logic lives here exactly once:
    detect -> log incident (if needed) -> store user msg
    -> call LLM -> store reply -> return ChatResult

Neither main.py nor the API route contains any of this logic.
They only call process_chat() and use the result.
"""

import re
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from sqlmodel import Session

from database import repository
from detector import detect
from llm_client import get_llm_response
from prompts import SYSTEM_PROMPT
from config import MODEL_NAME
from logger import logger
import crises_mirror


# ---------------------------------------------------------------------------
# Result type returned to the caller
# ---------------------------------------------------------------------------

@dataclass
class ChatResult:
    """Structured return value from process_chat()."""
    session_id: str
    message: str           # original user input
    reply: str             # assistant response
    category: str          # SAFE / LOW_RISK / MEDIUM_RISK / HIGH_RISK
    confidence: float      # 0.0 – 1.0
    processing_time_ms: float
    provider: str          # LLM model identifier
    session_title: Optional[str]


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _extract_name(db: Session, session_id: str, current_message: str) -> str:
    """
    Try to extract the user's first name from past messages or the current one.
    Used only when logging a non-SAFE incident.
    Falls back to "Unknown" if no name found.
    """
    patterns = [
        r"[Mm]y name is\s+([A-Za-z]+)",
        r"[Ii] am\s+([A-Za-z]+)",
        r"[Ii]'m\s+([A-Za-z]+)",
    ]

    past_messages = repository.get_messages(db, session_id)
    for msg in reversed(past_messages):
        if msg.role == "user":
            for pattern in patterns:
                match = re.search(pattern, msg.content)
                if match:
                    return match.group(1).strip()

    for pattern in patterns:
        match = re.search(pattern, current_message)
        if match:
            return match.group(1).strip()

    return "Unknown"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def process_chat(db: Session, session_id: str, message: str) -> ChatResult:
    """
    Execute the full chat workflow for a given session and user message.

    Parameters
    ----------
    db         : active SQLModel Session (caller owns the transaction boundary)
    session_id : identifies which session to read/write
    message    : the user's raw input text

    Returns
    -------
    ChatResult with the assistant reply and all metadata.

    Workflow
    --------
    1. Ensure the session row exists (create if first message).
    2. Run the LLM-based risk classifier (detector).
    3. If not SAFE → persist an incident record.
    4. Store the user message in the DB.
    5. Fetch the last 10 messages as conversation context.
    6. Call the LLM for a reply.
    7. Store the assistant reply.
    8. Return a ChatResult with timing, provider, and session title.
    """
    start = time.monotonic()

    # 1. Ensure session exists
    repository.get_or_create_session(db, session_id)

    # 2. Classify the message
    detection = detect(message)

    # 3. Persist incident if flagged
    if detection.category != "SAFE":
        name = _extract_name(db, session_id, message)
        repository.create_incident(
            db=db,
            name=name,
            timestamp=datetime.now(),
            category=detection.category,
            confidence=detection.confidence,
            reason=detection.details,
            message=message,
        )
        # Mirror to crises_store/crises_detection.json AFTER SQLite write
        crises_mirror.append_incident(
            timestamp=datetime.now(),
            session_id=session_id,
            username=name,
            category=detection.category,
            confidence=detection.confidence,
            reason=detection.details,
            message=message,
        )
        logger.warning(
            "ChatService | incident logged session=%s category=%s",
            session_id,
            detection.category,
        )

    # 4. Store user message
    repository.add_message(db, session_id, "user", message)

    # 5. Build conversation context
    last_messages = repository.get_last_messages(db, session_id, limit=10)
    conversation = [{"role": m.role, "content": m.content} for m in last_messages]

    # 6. Call LLM
    reply = get_llm_response(system_prompt=SYSTEM_PROMPT, conversation=conversation)

    # 7. Store assistant reply
    repository.add_message(db, session_id, "assistant", reply)

    # 8. Collect metadata
    session_row = repository.get_session_by_id(db, session_id)
    elapsed_ms = round((time.monotonic() - start) * 1000, 2)

    logger.info(
        "ChatService | session=%s category=%s time=%.0fms",
        session_id,
        detection.category,
        elapsed_ms,
    )

    return ChatResult(
        session_id=session_id,
        message=message,
        reply=reply,
        category=detection.category,
        confidence=detection.confidence,
        processing_time_ms=elapsed_ms,
        provider=MODEL_NAME,
        session_title=session_row.title if session_row else None,
    )
