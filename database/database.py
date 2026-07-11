"""
database/database.py

SQLite engine configuration and session management using SQLModel.

Responsibilities:
  - Create the SQLite engine from DATABASE_URL in config.
  - Provide a context-managed session via get_session().
  - Expose init_db() to create all tables on first run.
"""

from sqlmodel import SQLModel, Session, create_engine
from config import DATABASE_URL
from logger import logger

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
# connect_args={"check_same_thread": False} is required for SQLite so that
# the same connection can be used across different calls in the same thread.
# echo=False keeps SQL statements out of the console.
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)


# ---------------------------------------------------------------------------
# Table Initialisation
# ---------------------------------------------------------------------------
def init_db() -> None:
    """
    Create all tables defined by SQLModel metadata if they do not exist.
    Called once at application startup — safe to call multiple times.
    """
    # Models must be imported before create_all so their metadata is registered.
    import database.models  # noqa: F401
    import os

    try:
        if DATABASE_URL.startswith("sqlite:///"):
            path = DATABASE_URL.replace("sqlite:///", "")
            parent_dir = os.path.dirname(os.path.abspath(path))
            os.makedirs(parent_dir, exist_ok=True)
            
        SQLModel.metadata.create_all(engine)
        logger.info("Database initialised successfully.")
    except Exception as error:
        logger.exception("Database initialisation failed: %s", error)
        raise


# ---------------------------------------------------------------------------
# Session Factory
# ---------------------------------------------------------------------------
def get_session() -> Session:
    """
    Return a new SQLModel Session bound to the engine.

    Usage (always use as context manager):

        with get_session() as session:
            session.add(record)
            session.commit()
    """
    return Session(engine)
