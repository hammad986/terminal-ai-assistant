"""
api/schemas/auth.py

Pydantic schemas for authentication endpoints.
"""

from pydantic import BaseModel, Field
from datetime import datetime


class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="The desired username")
    password: str = Field(..., min_length=6, description="The plaintext password")


class UserLoginRequest(BaseModel):
    username: str
    password: str


class AuthTokenResponse(BaseModel):
    success: bool = True
    access_token: str
    token_type: str = "bearer"
    username: str


class UserInfoResponse(BaseModel):
    success: bool = True
    username: str
    created_at: datetime


class AuthErrorResponse(BaseModel):
    success: bool = False
    error: dict
