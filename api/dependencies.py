"""
api/dependencies.py

FastAPI dependency functions shared across all routes.

get_db()                — yields a DB session for API routes
get_current_user()      — validates Bearer token (for API / Swagger)
get_current_user_from_cookie() — validates HTTP-only cookie (for browser UI)
get_current_user_flexible()    — accepts EITHER Bearer OR cookie (for /chat)
"""

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session, select
from typing import Generator, Optional

from database.database import engine
from database.models import User
from auth_service import verify_access_token

# Bearer token scheme for Swagger UI
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

COOKIE_NAME = "access_token"


# ---------------------------------------------------------------------------
# Database session
# ---------------------------------------------------------------------------

def get_db() -> Generator[Session, None, None]:
    """
    Yield a SQLModel database session for the duration of a request.
    FastAPI calls this via Depends(get_db).
    """
    with Session(engine) as db:
        yield db


# ---------------------------------------------------------------------------
# Bearer token auth (API / Swagger clients)
# ---------------------------------------------------------------------------

def get_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Validate the Bearer token and return the current user.
    Raises HTTP 401 if the token is missing, invalid, or expired.
    Used by all JSON API routes.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authentication required."},
        )

    payload = verify_access_token(token)
    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Invalid or expired access token."},
        )

    username = payload["sub"]
    user = db.exec(select(User).where(User.username == username)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "USER_NOT_FOUND", "message": "User not found."},
        )
    return user


# ---------------------------------------------------------------------------
# Cookie auth (browser UI)
# ---------------------------------------------------------------------------

def get_current_user_from_cookie(
    request: Request,
    db: Session = Depends(get_db),
) -> Optional[User]:
    """
    Read the HTTP-only access_token cookie and return the current user.
    Returns None (not an exception) if the cookie is missing or invalid —
    the calling route handles the redirect.
    """
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None

    payload = verify_access_token(token)
    if not payload or not payload.get("sub"):
        return None

    return db.exec(select(User).where(User.username == payload["sub"])).first()


# ---------------------------------------------------------------------------
# Flexible auth: accepts EITHER Bearer header OR cookie
# Used by /api/v1/chat so that both the browser UI and Swagger work.
# ---------------------------------------------------------------------------

def get_current_user_flexible(
    request: Request,
    bearer_token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Accept authentication from either:
      - Authorization: Bearer <token>  (Swagger, API clients, CLI)
      - HTTP-only cookie 'access_token'  (browser UI)

    Raises HTTP 401 if neither is present or valid.
    """
    # Priority 1: Bearer header
    token = bearer_token

    # Priority 2: Cookie fallback
    if not token:
        token = request.cookies.get(COOKIE_NAME)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authentication required."},
        )

    payload = verify_access_token(token)
    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": "Invalid or expired access token."},
        )

    username = payload["sub"]
    user = db.exec(select(User).where(User.username == username)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "USER_NOT_FOUND", "message": "User not found."},
        )
    return user
