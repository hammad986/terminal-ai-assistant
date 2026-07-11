"""
token_store.py

Platform-aware JWT token storage for the CLI.

Tokens are stored as JSON files in a dedicated application directory:
  Windows   : %USERPROFILE%\\.terminal_ai\\token.json
  Linux/Mac : ~/.terminal_ai/token.json

This avoids cluttering the home directory root.
"""

import os
import json
from typing import Optional


# ---------------------------------------------------------------------------
# Path helpers
# ---------------------------------------------------------------------------

def _get_token_dir() -> str:
    """Return the platform-specific token storage directory, creating it if needed."""
    base = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    token_dir = os.path.join(base, ".terminal_ai")
    os.makedirs(token_dir, exist_ok=True)
    return token_dir


def _get_token_path() -> str:
    return os.path.join(_get_token_dir(), "token.json")


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def save_token(token: str, username: str) -> None:
    """Persist a JWT token and username to the token store."""
    data = {"access_token": token, "username": username}
    with open(_get_token_path(), "w", encoding="utf-8") as f:
        json.dump(data, f)


def load_token() -> Optional[dict]:
    """
    Load the stored token file.
    Returns a dict with 'access_token' and 'username', or None if not found.
    """
    path = _get_token_path()
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def delete_token() -> bool:
    """Delete the token file. Returns True if it existed, False otherwise."""
    path = _get_token_path()
    if os.path.exists(path):
        os.remove(path)
        return True
    return False


def get_valid_token() -> Optional[dict]:
    """
    Load the stored token and verify it is not expired.
    Returns the token dict if valid, None if missing or expired.
    """
    data = load_token()
    if not data:
        return None

    from auth_service import verify_access_token
    payload = verify_access_token(data["access_token"])
    if not payload:
        # Token exists but is expired/invalid — clean it up
        delete_token()
        return None

    # Update username from payload in case it drifted
    data["username"] = payload.get("sub", data.get("username", ""))
    return data
