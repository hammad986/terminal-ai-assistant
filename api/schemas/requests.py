"""
api/schemas/requests.py

Pydantic models for incoming request bodies.
Kept minimal — only fields that are actually needed.
"""

from typing import Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Body for POST /chat."""

    session_id: Optional[str] = Field(
        default=None,
        description=(
            "Session to continue. "
            "If omitted, a new session is created automatically."
        ),
        min_length=1,
        max_length=64,
    )
    message: str = Field(
        ...,
        description="The user's message to the assistant.",
        min_length=1,
        max_length=4000,
    )

    model_config = {"json_schema_extra": {"examples": [
        {"message": "Hello, how are you?"},
        {"session_id": "abc123def456", "message": "I feel really anxious today."},
    ]}}


class BackupRequest(BaseModel):
    """Body for POST /backup. All fields are optional."""

    backup_dir: str = Field(
        default="backups",
        description="Directory where the backup file will be written.",
        min_length=1,
    )

    model_config = {"json_schema_extra": {"examples": [
        {"backup_dir": "backups"},
    ]}}
