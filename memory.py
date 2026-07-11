"""
memory.py

Conversation memory management — SQLite backend via SQLModel.

Public API (unchanged — all callers work without modification):

    add_message(role, content)
    get_conversation()
    get_last_messages(limit=10)
    clear_memory()

Phase 2 changes:
  - Removed ensure_chat_directory() call (no JSON filesystem dependency).
  - Removed create_session_filename import (unused).
  - Session timestamps (updated_at, last_accessed_at) updated automatically
    by the repository on every read/write.
  - Session title auto-set from first user message via repository.
"""

from database.database import get_session
from database import repository
from utils import generate_session_id
from logger import logger


# ---------------------------------------------------------------------------
# Session identity
# ---------------------------------------------------------------------------
# Each application run gets a unique 12-character hex session ID.
CURRENT_SESSION_ID: str = generate_session_id()

logger.info("Memory | active session_id=%s", CURRENT_SESSION_ID)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def add_message(role: str, content: str) -> None:
    """
    Append a new message to the current session.

    Parameters
    ----------
    role : str
        "user" or "assistant"
    content : str
        Full text of the message.
    """
    with get_session() as db:
        repository.add_message(db, CURRENT_SESSION_ID, role, content)


def get_conversation() -> list[dict]:
    """
    Return the complete conversation for the current session.

    Returns
    -------
    list[dict]
        Each dict has keys "role" and "content", identical to the old
        JSON format so all callers work without changes.
    """
    with get_session() as db:
        messages = repository.get_messages(db, CURRENT_SESSION_ID)
        return [{"role": m.role, "content": m.content} for m in messages]


def get_last_messages(limit: int = 10) -> list[dict]:
    """
    Return the last N messages for the current session.

    Parameters
    ----------
    limit : int
        Maximum number of messages to return (default 10).

    Returns
    -------
    list[dict]
        Each dict has keys "role" and "content".
    """
    with get_session() as db:
        messages = repository.get_last_messages(db, CURRENT_SESSION_ID, limit)
        return [{"role": m.role, "content": m.content} for m in messages]


def clear_memory() -> None:
    """Delete all messages for the current session from the database."""
    with get_session() as db:
        repository.delete_messages(db, CURRENT_SESSION_ID)


# ---------------------------------------------------------------------------
# Additional helpers (kept for internal use)
# ---------------------------------------------------------------------------

def get_total_messages() -> int:
    """Return total number of messages in the current session."""
    with get_session() as db:
        return repository.count_messages(db, CURRENT_SESSION_ID)


def delete_last_message() -> None:
    """Delete the last message in the current session."""
    with get_session() as db:
        messages = repository.get_messages(db, CURRENT_SESSION_ID)
        if messages:
            db.delete(messages[-1])
            db.commit()
