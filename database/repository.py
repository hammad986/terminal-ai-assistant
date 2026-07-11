"""
database/repository.py

CRUD and query methods for all three tables.

Design rules (unchanged from Phase 1):
  - No abstract base classes, no inheritance, no generic patterns.
  - Every function takes an explicit db: Session argument.
  - Grouped by domain, ordered from most-used to least-used.
  - Easy to read in under 5 minutes.

Phase 2 additions:
  Session  — list_sessions, delete_session, rename_session, search_sessions,
             count_sessions, update_session_timestamps, set_session_title
  Message  — search_messages, count_messages  (message_index auto-assigned)
  Stats    — get_db_stats
"""

from datetime import datetime
from typing import Optional
from sqlmodel import Session, select, func

from database.models import Session as ChatSession, Message, Incident
from logger import logger


# ===========================================================================
# Internal helpers
# ===========================================================================

def _next_message_index(db: Session, session_id: str) -> int:
    """Return the next sequential message_index for a session."""
    statement = select(func.count(Message.id)).where(
        Message.session_id == session_id
    )
    count = db.exec(statement).one()
    return count  # 0-based: first message gets index 0


def _touch_session(db: Session, session_id: str) -> None:
    """
    Update updated_at and last_accessed_at to now.
    Called internally whenever a session is written to or read.
    """
    chat_session = get_session_by_id(db, session_id)
    if chat_session:
        now = datetime.now()
        chat_session.updated_at = now
        chat_session.last_accessed_at = now
        db.add(chat_session)
        db.commit()


def _touch_last_accessed(db: Session, session_id: str) -> None:
    """Update only last_accessed_at (for read operations)."""
    chat_session = get_session_by_id(db, session_id)
    if chat_session:
        chat_session.last_accessed_at = datetime.now()
        db.add(chat_session)
        db.commit()


# ===========================================================================
# Session Repository
# ===========================================================================

def create_session(db: Session, session_id: str, title: Optional[str] = None) -> ChatSession:
    """
    Insert a new chat session record.
    Raises ValueError if session_id already exists.
    """
    existing = get_session_by_id(db, session_id)
    if existing:
        raise ValueError(f"Session '{session_id}' already exists.")

    now = datetime.now()
    chat_session = ChatSession(
        session_id=session_id,
        title=title,
        created_at=now,
        updated_at=now,
        last_accessed_at=now,
    )
    db.add(chat_session)
    db.commit()
    db.refresh(chat_session)
    logger.info("SessionRepo | created session_id=%s", session_id)
    return chat_session


def get_session_by_id(db: Session, session_id: str) -> Optional[ChatSession]:
    """Return the session row for the given session_id, or None."""
    statement = select(ChatSession).where(ChatSession.session_id == session_id)
    return db.exec(statement).first()


def get_or_create_session(db: Session, session_id: str) -> ChatSession:
    """
    Return existing session or create it on the fly.
    Primary entry point used by memory.py.
    """
    existing = get_session_by_id(db, session_id)
    if existing:
        return existing
    return create_session(db, session_id)


def list_sessions(db: Session) -> list[ChatSession]:
    """
    Return all sessions ordered by last_accessed_at descending
    (most recently used first).
    """
    statement = select(ChatSession).order_by(ChatSession.last_accessed_at.desc())
    return list(db.exec(statement).all())


def delete_session(db: Session, session_id: str) -> bool:
    """
    Delete a session and all its messages (cascade).
    Returns True if deleted, False if not found.
    """
    chat_session = get_session_by_id(db, session_id)
    if not chat_session:
        logger.warning("SessionRepo | delete_session: session_id=%s not found", session_id)
        return False
    db.delete(chat_session)
    db.commit()
    logger.info("SessionRepo | deleted session_id=%s", session_id)
    return True


def rename_session(db: Session, session_id: str, new_title: str) -> Optional[ChatSession]:
    """
    Set or update the title of a session.
    Returns the updated session, or None if not found.
    """
    chat_session = get_session_by_id(db, session_id)
    if not chat_session:
        logger.warning("SessionRepo | rename_session: session_id=%s not found", session_id)
        return None
    chat_session.title = new_title.strip()
    chat_session.updated_at = datetime.now()
    db.add(chat_session)
    db.commit()
    db.refresh(chat_session)
    logger.info("SessionRepo | renamed session_id=%s -> '%s'", session_id, new_title)
    return chat_session


def set_session_title(db: Session, session_id: str, title: str) -> None:
    """
    Set the title only if none is currently set.
    Used to auto-title a session from the first user message.
    """
    chat_session = get_session_by_id(db, session_id)
    if chat_session and not chat_session.title:
        chat_session.title = title[:80]  # cap at 80 chars
        chat_session.updated_at = datetime.now()
        db.add(chat_session)
        db.commit()


def search_sessions(db: Session, query: str) -> list[ChatSession]:
    """
    Search sessions by title (case-insensitive partial match).
    Returns sessions whose title contains the query string.
    """
    statement = select(ChatSession).where(
        ChatSession.title.ilike(f"%{query}%")
    ).order_by(ChatSession.last_accessed_at.desc())
    return list(db.exec(statement).all())


def count_sessions(db: Session) -> int:
    """Return the total number of sessions in the database."""
    statement = select(func.count(ChatSession.id))
    return db.exec(statement).one()


# ===========================================================================
# Message Repository
# ===========================================================================

def add_message(
    db: Session,
    session_id: str,
    role: str,
    content: str,
) -> Message:
    """
    Append a message to the given session.

    - Auto-creates the session if it doesn't exist.
    - Assigns message_index for deterministic ordering.
    - Touches session timestamps.
    - Auto-sets session title from first user message.
    """
    get_or_create_session(db, session_id)

    idx = _next_message_index(db, session_id)
    message = Message(
        session_id=session_id,
        message_index=idx,
        role=role,
        content=content,
    )
    db.add(message)
    db.commit()
    db.refresh(message)

    # Update session timestamps
    _touch_session(db, session_id)

    # Auto-title: use first user message (trimmed to 60 chars)
    if role == "user" and idx == 0:
        set_session_title(db, session_id, content[:60])

    return message


def get_messages(db: Session, session_id: str) -> list[Message]:
    """
    Return all messages for a session ordered by message_index
    (deterministic, independent of insertion id).
    """
    _touch_last_accessed(db, session_id)
    statement = (
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(Message.message_index)
    )
    return list(db.exec(statement).all())


def get_last_messages(db: Session, session_id: str, limit: int = 10) -> list[Message]:
    """Return the last N messages for a session."""
    all_messages = get_messages(db, session_id)
    return all_messages[-limit:]


def delete_messages(db: Session, session_id: str) -> int:
    """
    Delete all messages for a session (clear memory).
    Returns the number of rows deleted.
    """
    messages_raw = db.exec(
        select(Message).where(Message.session_id == session_id)
    ).all()
    count = len(messages_raw)
    for msg in messages_raw:
        db.delete(msg)
    db.commit()
    _touch_session(db, session_id)
    logger.info("MessageRepo | cleared %d messages for session_id=%s", count, session_id)
    return count


def search_messages(db: Session, query: str, session_id: Optional[str] = None) -> list[Message]:
    """
    Full-text search across message content (case-insensitive).

    Parameters
    ----------
    query      : str  — search term
    session_id : str  — if provided, restrict search to that session only
    """
    statement = select(Message).where(
        Message.content.ilike(f"%{query}%")
    )
    if session_id:
        statement = statement.where(Message.session_id == session_id)
    statement = statement.order_by(Message.session_id, Message.message_index)
    return list(db.exec(statement).all())


def count_messages(db: Session, session_id: Optional[str] = None) -> int:
    """
    Count messages.
    If session_id is provided, count only messages for that session.
    """
    statement = select(func.count(Message.id))
    if session_id:
        statement = statement.where(Message.session_id == session_id)
    return db.exec(statement).one()


# ===========================================================================
# Incident Repository
# ===========================================================================

def create_incident(
    db: Session,
    name: str,
    timestamp: datetime,
    category: str,
    confidence: float,
    reason: str,
    message: str,
) -> Incident:
    """Insert a new crisis detection incident record."""
    incident = Incident(
        name=name,
        timestamp=timestamp,
        category=category,
        confidence=confidence,
        reason=reason,
        message=message,
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    logger.info(
        "IncidentRepo | logged category=%s confidence=%.2f",
        category,
        confidence,
    )
    return incident


def get_all_incidents(db: Session) -> list[Incident]:
    """Return all incidents ordered by timestamp ascending."""
    statement = select(Incident).order_by(Incident.timestamp)
    return list(db.exec(statement).all())


def incident_exists(db: Session, timestamp: datetime, message: str) -> bool:
    """
    Check if an incident with this exact timestamp + message already exists.
    Used by the migration script to avoid duplicate imports.
    """
    statement = select(Incident).where(
        Incident.timestamp == timestamp,
        Incident.message == message,
    )
    return db.exec(statement).first() is not None


def count_incidents(db: Session) -> int:
    """Return total number of incidents logged."""
    statement = select(func.count(Incident.id))
    return db.exec(statement).one()


# ===========================================================================
# Statistics
# ===========================================================================

def get_db_stats(db: Session) -> dict:
    """
    Return a summary of database statistics.

    Keys returned:
      total_sessions, total_messages, total_incidents,
      oldest_session, latest_session
    """
    total_sessions = count_sessions(db)
    total_messages = count_messages(db)
    total_incidents = count_incidents(db)

    # Oldest session (earliest created_at)
    oldest_stmt = select(ChatSession).order_by(ChatSession.created_at.asc()).limit(1)
    oldest = db.exec(oldest_stmt).first()

    # Latest session (most recent created_at)
    latest_stmt = select(ChatSession).order_by(ChatSession.created_at.desc()).limit(1)
    latest = db.exec(latest_stmt).first()

    return {
        "total_sessions": total_sessions,
        "total_messages": total_messages,
        "total_incidents": total_incidents,
        "oldest_session": oldest.created_at.strftime("%Y-%m-%d %H:%M") if oldest else "N/A",
        "latest_session": latest.created_at.strftime("%Y-%m-%d %H:%M") if latest else "N/A",
    }
