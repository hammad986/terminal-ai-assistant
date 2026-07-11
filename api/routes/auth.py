"""
api/routes/auth.py

Authentication endpoints for Phase 5.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from typing import Any

from database.models import User
from api.dependencies import get_db, get_current_user
from api.schemas.auth import (
    UserRegisterRequest,
    UserLoginRequest,
    AuthTokenResponse,
    UserInfoResponse,
    AuthErrorResponse
)
from auth_service import hash_password, verify_password, create_access_token


router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


@router.post("/register", response_model=Any, status_code=status.HTTP_201_CREATED)
def register(request: UserRegisterRequest, db: Session = Depends(get_db)):
    """Register a new user."""
    # Check if user already exists
    existing_user = db.exec(select(User).where(User.username == request.username)).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "USER_EXISTS", "message": "Username already taken."}
        )
    
    # Create user
    new_user = User(
        username=request.username,
        password_hash=hash_password(request.password)
    )
    db.add(new_user)
    db.commit()
    
    return {"success": True, "message": "User registered successfully."}


@router.post("/login", response_model=AuthTokenResponse)
def login(request: UserLoginRequest, db: Session = Depends(get_db)):
    """Authenticate a user and return a JWT access token."""
    user = db.exec(select(User).where(User.username == request.username)).first()
    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Incorrect username or password."}
        )
    
    # Generate token
    token = create_access_token(data={"sub": user.username})
    
    return AuthTokenResponse(
        access_token=token,
        username=user.username
    )


@router.get("/me", response_model=UserInfoResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Get information about the currently logged-in user."""
    return UserInfoResponse(
        username=current_user.username,
        created_at=current_user.created_at
    )
