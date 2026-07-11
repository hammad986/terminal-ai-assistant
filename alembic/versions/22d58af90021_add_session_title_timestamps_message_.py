"""add_session_title_timestamps_message_index

Revision ID: 22d58af90021
Revises: e2f28f4e215c
Create Date: 2026-07-09 15:09:15.882432

Idempotent migration: checks for column existence before adding,
so it handles the partial-apply state from a failed previous attempt.
"""

from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op


# revision identifiers
revision: str = "22d58af90021"
down_revision: Union[str, Sequence[str], None] = "e2f28f4e215c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(conn, table_name: str, column_name: str) -> bool:
    """Check if a column already exists in a SQLite table."""
    rows = conn.execute(sa.text(f"PRAGMA table_info({table_name})")).fetchall()
    return any(row[1] == column_name for row in rows)


def _index_exists(conn, index_name: str) -> bool:
    """Check if an index already exists."""
    rows = conn.execute(
        sa.text("SELECT name FROM sqlite_master WHERE type='index' AND name=:n"),
        {"n": index_name}
    ).fetchall()
    return len(rows) > 0


def upgrade() -> None:
    """Upgrade schema — idempotent."""
    conn = op.get_bind()

    # -----------------------------------------------------------------------
    # messages: message_index
    # -----------------------------------------------------------------------
    if not _column_exists(conn, "messages", "message_index"):
        op.add_column(
            "messages",
            sa.Column("message_index", sa.Integer(), nullable=True),
        )
        conn.execute(sa.text(
            "UPDATE messages SET message_index = 0 WHERE message_index IS NULL"
        ))

    if not _index_exists(conn, "ix_messages_message_index"):
        op.create_index(
            "ix_messages_message_index",
            "messages",
            ["message_index"],
            unique=False,
        )

    # -----------------------------------------------------------------------
    # sessions: title
    # -----------------------------------------------------------------------
    if not _column_exists(conn, "sessions", "title"):
        op.add_column(
            "sessions",
            sa.Column("title", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        )

    # -----------------------------------------------------------------------
    # sessions: updated_at
    # -----------------------------------------------------------------------
    if not _column_exists(conn, "sessions", "updated_at"):
        op.add_column(
            "sessions",
            sa.Column("updated_at", sa.DateTime(), nullable=True),
        )

    # -----------------------------------------------------------------------
    # sessions: last_accessed_at
    # -----------------------------------------------------------------------
    if not _column_exists(conn, "sessions", "last_accessed_at"):
        op.add_column(
            "sessions",
            sa.Column("last_accessed_at", sa.DateTime(), nullable=True),
        )

    # Backfill both timestamp columns from created_at for existing rows
    conn.execute(sa.text(
        "UPDATE sessions SET updated_at = created_at "
        "WHERE updated_at IS NULL"
    ))
    conn.execute(sa.text(
        "UPDATE sessions SET last_accessed_at = created_at "
        "WHERE last_accessed_at IS NULL"
    ))


def downgrade() -> None:
    """Downgrade schema."""
    # SQLite does not support DROP COLUMN in older versions;
    # for a development project this is acceptable.
    # Full downgrade would require recreating the tables.
    pass
