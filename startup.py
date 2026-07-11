"""
startup.py

Application startup checks — called once before the server accepts requests.

Responsibilities:
  1. Validate all required environment variables.
  2. Initialise the database and run a health check.
  3. Print a human-readable startup banner.

Keeping this logic here (not scattered across main.py / api/app.py)
means both the CLI and the API server share the same startup guarantees.
"""

import sys
from logger import logger
from config import API_KEY, APP_NAME, APP_VERSION, MODEL_NAME, DATABASE_URL, JWT_SECRET


# ---------------------------------------------------------------------------
# Step 1 — Environment validation
# ---------------------------------------------------------------------------

def validate_environment() -> None:
    """
    Check that all required environment variables are present.
    Exits the process with a clear message if any are missing.
    """
    errors: list[str] = []

    if not API_KEY:
        errors.append(
            "  OPENROUTER_API_KEY is not set.\n"
            "  -> Get your key at https://openrouter.ai/keys\n"
            "  -> Add it to your .env file:  OPENROUTER_API_KEY=sk-or-..."
        )

    if not DATABASE_URL:
        errors.append(
            "  DATABASE_URL is not set.\n"
            "  -> Add it to your .env file:  DATABASE_URL=sqlite:///assistant.db"
        )
        
    if not JWT_SECRET:
        errors.append(
            "  JWT_SECRET is not set.\n"
            "  -> Generate a random secret and add it to your .env file."
        )
    elif len(JWT_SECRET) < 32:
        errors.append(
            "  JWT_SECRET is too short.\n"
            "  -> It must be at least 32 characters long for security."
        )

    if errors:
        logger.critical("=" * 60)
        logger.critical("  Startup failed — missing required configuration:")
        logger.critical("=" * 60)
        for err in errors:
            logger.critical(err)
        logger.critical("")
        logger.critical("  Copy .env.example to .env and fill in your values.")
        logger.critical("=" * 60)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Step 2 — Database initialisation + health check
# ---------------------------------------------------------------------------

def initialize_database() -> None:
    """
    Create tables (if they don't exist) and run a health check.
    Exits cleanly if the database cannot be reached.
    """
    from database.database import init_db
    from database.utils import health_check

    init_db()

    result = health_check()
    if result["status"] != "ok":
        logger.critical(
            "Startup failed — database health check returned: %s",
            result["message"],
        )
        sys.exit(1)


# ---------------------------------------------------------------------------
# Step 3 — Startup banner
# ---------------------------------------------------------------------------

def print_startup_banner(host: str = "localhost", port: int = 8000) -> None:
    """Log a clean, human-readable startup summary to the console."""
    from database.utils import get_db_size

    db_info = get_db_size()

    logger.info("=" * 60)
    logger.info("  %s  v%s", APP_NAME, APP_VERSION)
    logger.info("=" * 60)
    logger.info("  Provider   : %s", MODEL_NAME)
    logger.info("  Database   : %s  (%s)", DATABASE_URL, db_info["human"])
    logger.info("  API Server : http://%s:%d", host, port)
    logger.info("  Docs       : http://%s:%d/docs", host, port)
    logger.info("=" * 60)


# ---------------------------------------------------------------------------
# Composed entry point — called from api/app.py on_startup
# ---------------------------------------------------------------------------

def run_startup(host: str = "localhost", port: int = 8000) -> None:
    """
    Run all startup checks in the correct order.

    Parameters
    ----------
    host : str  — displayed in the startup banner
    port : int  — displayed in the startup banner
    """
    validate_environment()
    initialize_database()
    print_startup_banner(host=host, port=port)
