"""Session-token helpers for email+password accounts.

Sign-in is currently switched off (every data endpoint is open), so nothing
imports this module. Kept so email+password accounts can be re-enabled later:
mint our own short-lived session JWT (HS256, signed with settings.jwt_secret)
and require it on a route via the `require_auth` dependency.

Google sign-in (Google Identity Services / Google Cloud OAuth client) has been
removed entirely.
"""
from __future__ import annotations

import time

from fastapi import Header, HTTPException
from jose import jwt
from jose.exceptions import JWTError

from ..config import settings

def make_session_jwt(email: str, name: str = "") -> dict:
    """Mint our own session token after a successful sign-in."""
    now = int(time.time())
    exp = now + settings.jwt_ttl_hours * 3600
    token = jwt.encode(
        {"sub": email, "name": name, "iat": now, "exp": exp},
        settings.jwt_secret, algorithm="HS256",
    )
    return {"token": token, "email": email, "name": name, "exp": exp}


def make_verify_token(email: str) -> str:
    """A short-lived token embedded in the email-confirmation link. Purpose-tagged
    so it can't be used as a session token and vice-versa."""
    now = int(time.time())
    return jwt.encode(
        {"sub": email, "purpose": "verify", "iat": now,
         "exp": now + settings.verify_ttl_hours * 3600},
        settings.jwt_secret, algorithm="HS256")


def read_verify_token(token: str) -> str:
    """Return the email from a valid confirmation token, or raise ValueError."""
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except JWTError as exc:
        raise ValueError("this confirmation link is invalid or has expired") from exc
    if claims.get("purpose") != "verify" or not claims.get("sub"):
        raise ValueError("this confirmation link is invalid")
    return claims["sub"]


def _verify_session_jwt(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])


def require_auth(authorization: str = Header(None)) -> dict:
    """FastAPI dependency: 401 unless a valid, unexpired session JWT is present
    as `Authorization: Bearer <token>`. Returns the token claims on success."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "authentication required")
    token = authorization.split(" ", 1)[1].strip()
    try:
        return _verify_session_jwt(token)
    except JWTError as exc:
        raise HTTPException(401, f"invalid or expired session: {exc}") from exc
