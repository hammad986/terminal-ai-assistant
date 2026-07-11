"""
config.py

Central configuration — loads all settings from environment variables.

Environment variables are loaded from .env (via python-dotenv) with
sensible defaults where applicable.

Required variables (validated at startup by startup.py):
  OPENROUTER_API_KEY — your OpenRouter API key

Optional variables:
  DATABASE_URL       — defaults to sqlite:///storage/assistant.db
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# OpenRouter
# ---------------------------------------------------------------------------
API_KEY: str | None = os.getenv("OPENROUTER_API_KEY")

BASE_URL = "https://openrouter.ai/api/v1/chat/completions"

MODEL_NAME = "deepseek/deepseek-chat-v3-0324"

HEADERS = {
    "Authorization": f"Bearer {API_KEY or ''}",
    "Content-Type": "application/json",
    "HTTP-Referer": "http://localhost",
    "X-Title": "Sentinel AI",
}

# ---------------------------------------------------------------------------
# LLM settings
# ---------------------------------------------------------------------------
TEMPERATURE = 0.2
MAX_TOKENS = 1000
REQUEST_TIMEOUT = 30

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "storage" / "assistant.db"

# Override with DATABASE_URL=sqlite:////data/assistant.db in Docker/Render environments.
# Standard local uses the absolute resolved path to storage/.
DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH}")

# ---------------------------------------------------------------------------
# Application metadata
# ---------------------------------------------------------------------------
APP_NAME = "Sentinel AI"
APP_VERSION = "5.0.0"

# ---------------------------------------------------------------------------
# JWT Authentication
# ---------------------------------------------------------------------------
JWT_SECRET: str | None = os.getenv("JWT_SECRET")
JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))
