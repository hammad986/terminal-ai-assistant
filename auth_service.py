"""
auth_service.py

Handles password hashing (bcrypt) and JWT generation/verification.
Designed to be lightweight and standalone.
"""

import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from typing import Optional

from config import JWT_SECRET, JWT_ALGORITHM, JWT_EXPIRE_MINUTES


# ---------------------------------------------------------------------------
# Password Hashing
# ---------------------------------------------------------------------------

def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    # bcrypt requires bytes, so we encode/decode
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check if a plaintext password matches a bcrypt hash."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8")
    )


# ---------------------------------------------------------------------------
# JWT Management
# ---------------------------------------------------------------------------

def create_access_token(data: dict) -> str:
    """
    Create a new JWT access token.
    Automatically injects the 'exp' (expiration) claim.
    """
    to_encode = data.copy()
    
    # Calculate expiration time
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    
    # Encode JWT using the configured secret and algorithm
    encoded_jwt = jwt.encode(
        to_encode,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )
    
    return encoded_jwt


def verify_access_token(token: str) -> Optional[dict]:
    """
    Decode and verify a JWT access token.
    Returns the decoded payload if valid, or None if invalid/expired.
    """
    try:
        decoded_payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM]
        )
        return decoded_payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
