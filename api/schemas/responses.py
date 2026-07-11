"""
api/schemas/responses.py

Pydantic response models for all API endpoints.

Design rules:
  - Every model is a plain Pydantic BaseModel (no SQLModel tables here).
  - Field names are camelCase-friendly via alias or just clear snake_case.
  - Optional fields use Optional[X] = None.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Health & Version
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    """Response for GET /health."""
    status: str = Field(description="'ok' or 'error'")
    db_status: str = Field(description="'ok' or 'error'")
    db_path: str
    db_size: str = Field(description="Human-readable file size, e.g. '44.0 KB'")
    tables: list[str]
    app_name: str
    app_version: str
    uptime_seconds: float
    uptime_human: str
    message: str


class VersionResponse(BaseModel):
    """Response for GET /version."""
    name: str
    version: str
    provider: str = Field(description="LLM model identifier in use")


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------

class SessionSummary(BaseModel):
    """A single session row returned in list and detail responses."""
    session_id: str
    title: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    last_accessed_at: Optional[datetime]
    message_count: int


class SessionListResponse(BaseModel):
    """Response for GET /sessions."""
    sessions: list[SessionSummary]
    total: int


class DeleteResponse(BaseModel):
    """Response for DELETE /sessions/{session_id}."""
    deleted: bool
    session_id: str


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------

class MessageOut(BaseModel):
    """A single message returned in GET /history/{session_id}."""
    role: str
    content: str
    message_index: int
    created_at: datetime


class HistoryResponse(BaseModel):
    """Response for GET /history/{session_id}."""
    session_id: str
    messages: list[MessageOut]
    total: int


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

class ChatResponse(BaseModel):
    """
    Response for POST /chat.

    Extended with processing_time_ms, provider, and session_title
    as approved in Phase 3 adjustments.
    """
    session_id: str
    message: str = Field(description="The original user message")
    reply: str = Field(description="The assistant's response")
    category: str = Field(description="Risk classification: SAFE / LOW_RISK / MEDIUM_RISK / HIGH_RISK")
    confidence: float = Field(description="Detector confidence score, 0.0 – 1.0")
    processing_time_ms: float = Field(description="Total time from request receipt to reply, in milliseconds")
    provider: str = Field(description="LLM model identifier used for this response")
    session_title: Optional[str] = Field(description="Auto-generated session title, if available")


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

class StatsResponse(BaseModel):
    """Response for GET /stats."""
    total_sessions: int
    total_messages: int
    total_incidents: int
    oldest_session: str
    latest_session: str
    db_size: str


# ---------------------------------------------------------------------------
# Backup & Check
# ---------------------------------------------------------------------------

class BackupResponse(BaseModel):
    """Response for POST /backup."""
    path: str
    size_human: str


class CheckResponse(BaseModel):
    """Response for POST /check."""
    status: str = Field(description="'ok' or 'error'")
    findings: list[str]
