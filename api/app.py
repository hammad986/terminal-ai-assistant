"""
api/app.py

FastAPI application factory.

Responsibilities:
  - Create the FastAPI instance with full OpenAPI metadata.
  - Mount the static files directory.
  - Configure Jinja2 templates.
  - Register all route modules (JSON API + HTML UI).
  - Run startup checks (env validation, DB init, Alembic migrations) on server start.
"""

import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from config import APP_NAME, APP_VERSION

# Route modules
from api.routes import auth, health, sessions, chat, history, stats, backup, ui


# ---------------------------------------------------------------------------
# OpenAPI tag metadata — shown as sections in Swagger UI
# ---------------------------------------------------------------------------
OPENAPI_TAGS = [
    {
        "name": "Auth",
        "description": "User authentication endpoints for JWT Bearer token generation.",
    },
    {
        "name": "Health",
        "description": (
            "Server and database health checks. "
            "Use **GET /api/v1/health** to verify the service is running and the "
            "database is reachable before making other requests."
        ),
    },
    {
        "name": "Chat",
        "description": (
            "Send messages to the AI assistant. "
            "Every message is silently classified for emotional risk. "
            "Non-SAFE messages are logged as incidents automatically."
        ),
    },
    {
        "name": "Sessions",
        "description": (
            "Manage conversation sessions. "
            "Each session is a continuous thread of messages with its own ID and auto-generated title."
        ),
    },
    {
        "name": "History",
        "description": (
            "Retrieve full message history for any session. "
            "Messages are always returned in deterministic order (by message_index)."
        ),
    },
    {
        "name": "Stats",
        "description": "Aggregate database statistics: total sessions, messages, incidents, and file size.",
    },
    {
        "name": "Maintenance",
        "description": (
            "Database maintenance utilities. "
            "Create timestamped backups and run SQLite integrity checks."
        ),
    },
]


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

def create_app() -> FastAPI:
    """
    Build and return the fully configured FastAPI application.
    Called once in run_api.py at module load time.
    """
    app = FastAPI(
        title=APP_NAME,
        version=APP_VERSION,
        description=(
            "## Sentinel AI — REST API\n\n"
            "A production-ready API layer for a crisis-aware AI assistant built on "
            "[OpenRouter](https://openrouter.ai). Every user message is silently classified "
            "for emotional risk using an LLM-based detector.\n\n"
            "### Key capabilities\n"
            "- **Multi-session chat** with persistent SQLite storage\n"
            "- **Automatic risk classification** (SAFE / LOW_RISK / MEDIUM_RISK / HIGH_RISK)\n"
            "- **Incident logging** for non-SAFE messages\n"
            "- **Session management** with auto-generated titles and timestamps\n"
            "- **Database backup and integrity checks**\n\n"
            "### Authentication\n"
            "All API routes (except `/api/v1/health` and `/api/v1/version`) require a "
            "**Bearer token**. Use `POST /api/v1/auth/login` to obtain one, then click "
            "**Authorize** above and paste the token.\n\n"
            "### Running the CLI\n"
            "```bash\npython main.py\n```\n\n"
            "### Running the API server\n"
            "```bash\npython run_api.py\n```\n\n"
            "### Browser UI\n"
            "Visit **http://localhost:8000/** after starting the server."
        ),
        contact={
            "name": "Sentinel AI",
            "url": "https://github.com/hammad986/terminal-ai-assistant",
        },
        license_info={
            "name": "MIT",
            "url": "https://opensource.org/licenses/MIT",
        },
        openapi_tags=OPENAPI_TAGS,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # ── Static files ────────────────────────────────────────────────────────
    # Resolve absolute path so the app works from any working directory.
    static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
    if os.path.isdir(static_dir):
        app.mount("/static", StaticFiles(directory=static_dir), name="static")

    # ── Startup hook ─────────────────────────────────────────────────────────
    @app.on_event("startup")
    def on_startup() -> None:
        from startup import run_startup
        run_startup(host="localhost", port=8000)

    # ── JSON API routes ──────────────────────────────────────────────────────
    app.include_router(auth.router)
    app.include_router(health.router)
    app.include_router(chat.router)
    app.include_router(sessions.router)
    app.include_router(history.router)
    app.include_router(stats.router)
    app.include_router(backup.router)

    # ── HTML UI routes (must come LAST — catch-all / path) ───────────────────
    app.include_router(ui.router)

    return app
