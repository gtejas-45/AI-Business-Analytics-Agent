"""
Authentication, Password Hashing, JWT Token Utilities, and FastAPI Auth Dependencies.

Uses Python standard library cryptography (PBKDF2-HMAC-SHA256 + HMAC-SHA256 signed JWTs)
so authentication works securely without fragile external binary dependencies.
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional

from fastapi import Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.models import User


# Secret key used to sign session tokens (set AUTH_SECRET_KEY in .env for production)
_DEFAULT_DEV_SECRET = "insightforge-ai-secure-session-key-2026-tejas-gaikwad"
SECRET_KEY = os.getenv("AUTH_SECRET_KEY", _DEFAULT_DEV_SECRET)
TOKEN_EXPIRY_SECONDS = int(os.getenv("AUTH_TOKEN_EXPIRY_HOURS", "72")) * 3600

# Owner email automatically receives admin privileges upon registration
OWNER_ADMIN_EMAILS = {
    email.strip().lower()
    for email in os.getenv(
        "ADMIN_EMAILS",
        "tejgaikwad45@gmail.com,admin@insightforge.ai",
    ).split(",")
    if email.strip()
}


def _b64url_encode(raw: bytes) -> str:
    """Encode bytes into URL-safe base64 without padding."""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    """Decode URL-safe base64 with automatic padding restoration."""
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode((encoded + padding).encode("ascii"))


def hash_password(password: str) -> str:
    """
    Hash a plain-text password using PBKDF2-HMAC-SHA256 with a random 16-byte salt.
    Format: pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>
    """
    if not password or len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")
    iterations = 120_000
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return f"pbkdf2_sha256${iterations}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plain-text password against its stored PBKDF2 hash."""
    try:
        scheme, iter_str, salt_hex, expected_hex = stored_hash.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
        )
        return hmac.compare_digest(derived.hex(), expected_hex)
    except Exception:
        return False


def create_access_token(user_id: str, email: str, role: str) -> str:
    """Create a signed HMAC-SHA256 JWT token valid for TOKEN_EXPIRY_SECONDS."""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "iat": now,
        "exp": now + TOKEN_EXPIRY_SECONDS,
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict:
    """Verify token signature and expiration, returning the decoded payload."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Malformed token.")
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(
            SECRET_KEY.encode("utf-8"),
            signing_input,
            hashlib.sha256,
        ).digest()
        actual_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            raise ValueError("Invalid token signature.")
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("Session token has expired. Please sign in again.")
        return payload
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired authentication token: {exc}",
        )


def mask_email(email: str) -> str:
    """
    Mask an email address for privacy-preserving admin activity logs.
    Example: 'tejas.gaikwad@gmail.com' -> 'te***@gmail.com'
    """
    if not email or "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    prefix = local[:2] if len(local) >= 2 else local[:1]
    return f"{prefix}***@{domain}"


def extract_bearer_token(request: Request, token_param: Optional[str] = None) -> Optional[str]:
    """
    Extract JWT token either from the Authorization: Bearer header
    or from an optional ?token= query parameter (used for PDF/Excel/Chart downloads).
    """
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    if token_param:
        return token_param.strip()
    return None


def get_current_user(
    request: Request,
    token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency that enforces an authenticated active user."""
    raw_token = extract_bearer_token(request, token)
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in required to access this feature.",
        )

    payload = decode_access_token(raw_token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or disabled.",
        )
    return user


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    """FastAPI dependency that restricts access to administrator accounts."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access is required for this resource.",
        )
    return current_user
