"""
database/models.py

SQLModel table definitions for the Sentinel AI.

Tables:
  - sessions   : one row per chat session
  - messages   : one row per message, linked to a session
  - incidents  : one row per detected non-SAFE message

Phase 2 additions:
  Session  — title, updated_at, last_accessed_at
  Message  — message_index (deterministic ordering)
"""

from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel, Relationship


# ---------------------------------------------------------------------------
# Session
# ---------------------------------------------------------------------------
class Session(SQLModel, table=True):
    """
    Represents one chat session.

    session_id       — 12-character hex string (from utils.generate_session_id)
    title            — human-readable label; auto-set from first user message
    created_at       — when the session was started
    updated_at       — updated every time a message is added
    last_accessed_at — updated every time the session is read
    """

    __tablename__ = "sessions"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(index=True, unique=True, nullable=False)
    title: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    last_accessed_at: datetime = Field(default_factory=datetime.now)

    # One session -> many messages (cascade delete)
    messages: list["Message"] = Relationship(
        back_populates="session",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


# ---------------------------------------------------------------------------
# Message
# ---------------------------------------------------------------------------
class Message(SQLModel, table=True):
    """
    A single message inside a session.

    message_index — zero-based position within the session;
                    guarantees deterministic ordering independent of id.
    role          — "user" or "assistant"
    content       — full text of the message
    """

    __tablename__ = "messages"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(
        foreign_key="sessions.session_id",
        index=True,
        nullable=False,
    )
    message_index: int = Field(default=0, index=True)
    role: str = Field(nullable=False)
    content: str = Field(nullable=False)
    created_at: datetime = Field(default_factory=datetime.now)

    # Back-reference to parent session
    session: Optional[Session] = Relationship(back_populates="messages")


# ---------------------------------------------------------------------------
# Incident
# ---------------------------------------------------------------------------
class Incident(SQLModel, table=True):
    """
    A logged crisis / non-SAFE detection event.
    """

    __tablename__ = "incidents"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(nullable=False)
    timestamp: datetime = Field(default_factory=datetime.now, index=True)
    category: str = Field(nullable=False, index=True)
    confidence: float = Field(nullable=False)
    reason: str = Field(nullable=False)
    message: str = Field(nullable=False)


# ---------------------------------------------------------------------------
# User (Phase 5 Authentication)
# ---------------------------------------------------------------------------
class User(SQLModel, table=True):
    """
    Represents a registered user of the CLI / API.

    username      — unique identifier for login
    password_hash — bcrypt hash of the user's password
    created_at    — account creation timestamp
    """

    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True, nullable=False)
    password_hash: str = Field(nullable=False)
    created_at: datetime = Field(default_factory=datetime.now)
