"""
api/routes/ui.py

HTML web-UI routes served by FastAPI + Jinja2.

Public  :  GET/POST /login      — login form
           GET/POST /register   — registration form
           GET      /logout     — clear cookie -> redirect /login
           GET      /           — root redirect

Protected: GET /chat            — chatbot interface

Authentication is handled via an HTTP-only cookie named 'access_token'.
The cookie is set on successful login and cleared on logout.

Note: Uses Starlette 1.2+ TemplateResponse signature:
      templates.TemplateResponse(request, "template.html", context_dict)
"""

from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, PlainTextResponse, Response
from fastapi.templating import Jinja2Templates
from jinja2 import Environment, FileSystemLoader
from sqlmodel import Session, select
from typing import Optional
import json
import os

from database.models import User
from database import repository
from api.dependencies import get_db
from auth_service import verify_password, hash_password, create_access_token, verify_access_token
from utils import generate_session_id
from datetime import datetime

router = APIRouter(tags=["UI"])

# Resolve absolute path to templates/ directory.
# Using an explicit Environment + FileSystemLoader for compatibility with
# Python 3.14 and Starlette 1.2+.
_PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
_TEMPLATES_DIR = os.path.join(_PROJECT_ROOT, "templates")
_jinja_env = Environment(
    loader=FileSystemLoader(_TEMPLATES_DIR),
    autoescape=True,
)
templates = Jinja2Templates(env=_jinja_env)

COOKIE_NAME = "access_token"
COOKIE_MAX_AGE = 60 * 60 * 24  # 24 hours in seconds


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_user_from_cookie(request: Request, db: Session) -> Optional[str]:
    """
    Read the access_token cookie and return the username if valid and exists in DB, else None.
    """
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    payload = verify_access_token(token)
    if not payload:
        return None
    username = payload.get("sub")
    if not username:
        return None
    # Verify user actually exists in DB
    user = db.exec(select(User).where(User.username == username)).first()
    if not user:
        return None
    return username


def _set_auth_cookie(response, token: str) -> None:
    """Set the HTTP-only access_token cookie on a response."""
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,       # not accessible from JS
        samesite="lax",      # CSRF protection
        max_age=COOKIE_MAX_AGE,
        path="/",
    )


def _clear_auth_cookie(response) -> None:
    """Clear the access_token cookie."""
    response.delete_cookie(key=COOKIE_NAME, path="/")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/", include_in_schema=False)
def root(request: Request, db: Session = Depends(get_db)):
    """Redirect root to /chat if authenticated, else /login."""
    username = _get_user_from_cookie(request, db)
    if username:
        return RedirectResponse(url="/chat", status_code=302)
    return RedirectResponse(url="/login", status_code=302)


# -- Login ------------------------------------------------------------------

@router.get("/login", response_class=HTMLResponse, include_in_schema=False)
def login_page(request: Request, db: Session = Depends(get_db)):
    """Serve the login form. Redirect to /chat if already authenticated."""
    username = _get_user_from_cookie(request, db)
    if username:
        return RedirectResponse(url="/chat", status_code=302)

    # Show expired-token notice or registration success
    error = None
    success = None
    if request.query_params.get("expired"):
        error = "Your session has expired. Please log in again."
    elif request.query_params.get("registered"):
        success = "Account created successfully. Please log in."

    # Starlette 1.2+ signature: TemplateResponse(request, name, context)
    return templates.TemplateResponse(
        request,
        "login.html",
        {"user": None, "error": error, "success": success},
    )


@router.post("/login", response_class=HTMLResponse, include_in_schema=False)
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Process the login form. On success, set cookie and redirect to /chat."""
    user = db.exec(select(User).where(User.username == username)).first()

    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "user": None,
                "error": "Invalid username or password.",
                "username_value": username,   # preserve field on failure
            },
            status_code=401,
        )

    # Issue JWT and set HTTP-only cookie
    token = create_access_token({"sub": user.username})
    response = RedirectResponse(url="/chat", status_code=302)
    _set_auth_cookie(response, token)
    return response


# -- Register ---------------------------------------------------------------

@router.get("/register", response_class=HTMLResponse, include_in_schema=False)
def register_page(request: Request):
    """Serve the registration form."""
    return templates.TemplateResponse(
        request,
        "register.html",
        {"user": None},
    )


@router.post("/register", response_class=HTMLResponse, include_in_schema=False)
def register_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Process the registration form. On success, redirect to /login."""
    if len(username) < 3:
        return templates.TemplateResponse(
            request,
            "register.html",
            {
                "user": None,
                "error": "Username must be at least 3 characters.",
                "username_value": username,
            },
            status_code=422,
        )

    if len(password) < 6:
        return templates.TemplateResponse(
            request,
            "register.html",
            {
                "user": None,
                "error": "Password must be at least 6 characters.",
                "username_value": username,
            },
            status_code=422,
        )

    existing = db.exec(select(User).where(User.username == username)).first()
    if existing:
        return templates.TemplateResponse(
            request,
            "register.html",
            {
                "user": None,
                "error": f"Username '{username}' is already taken.",
                "username_value": username,
            },
            status_code=409,
        )

    new_user = User(username=username, password_hash=hash_password(password))
    db.add(new_user)
    db.commit()

    return RedirectResponse(url="/login?registered=1", status_code=302)


# -- Chat (protected) -------------------------------------------------------

@router.get("/chat", response_class=HTMLResponse, include_in_schema=False)
def chat_page(request: Request, db: Session = Depends(get_db)):
    """Serve the chat interface. Redirect to /login if not authenticated."""
    username = _get_user_from_cookie(request, db)
    if not username:
        return RedirectResponse(url="/login", status_code=302)

    session_id = request.query_params.get("session_id")
    if not session_id:
        session_id = generate_session_id()
        
    return templates.TemplateResponse(
        request,
        "chat.html",
        {"user": username, "session_id": session_id},
    )


# -- Logout -----------------------------------------------------------------

@router.get("/logout", include_in_schema=False)
def logout(request: Request):
    """Clear the auth cookie and redirect to /login."""
    response = RedirectResponse(url="/login", status_code=302)
    _clear_auth_cookie(response)
    return response


# -- Incidents --------------------------------------------------------------

@router.get("/incidents", response_class=HTMLResponse, include_in_schema=False)
def incidents_page(request: Request, db: Session = Depends(get_db)):
    """Serve the crisis detection logs page."""
    username = _get_user_from_cookie(request, db)
    if not username:
        return RedirectResponse(url="/login", status_code=302)

    incidents = repository.get_all_incidents(db)
    return templates.TemplateResponse(
        request,
        "incidents.html",
        {"user": username, "incidents": incidents},
    )


# -- Export -----------------------------------------------------------------

@router.get("/export/{session_id}/{export_format}", include_in_schema=False)
def export_session(session_id: str, export_format: str, request: Request, db: Session = Depends(get_db)):
    """Export a specific session in JSON, TXT, or MD format."""
    username = _get_user_from_cookie(request, db)
    if not username:
        return RedirectResponse(url="/login", status_code=302)

    session = repository.get_session_by_id(db, session_id)
    if not session:
        return PlainTextResponse("Session not found.", status_code=404)

    messages = repository.get_messages(db, session_id)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"conversation_{session_id}_{timestamp}.{export_format}"
    
    if export_format == "json":
        data = [{"role": m.role, "content": m.content, "timestamp": m.created_at.isoformat()} for m in messages]
        content = json.dumps(data, indent=4, ensure_ascii=False)
        media_type = "application/json"
    elif export_format == "txt":
        lines = []
        for m in messages:
            lines.append(m.role.upper())
            lines.append(m.content)
            lines.append("-" * 60)
        content = "\n".join(lines)
        media_type = "text/plain"
    elif export_format == "md":
        lines = ["# Conversation Export\n"]
        for m in messages:
            lines.append(f"## {m.role.capitalize()}\n")
            lines.append(f"{m.content}\n")
        content = "\n".join(lines)
        media_type = "text/markdown"
    else:
        return PlainTextResponse("Invalid format.", status_code=400)

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename=\"{filename}\""}
    )
