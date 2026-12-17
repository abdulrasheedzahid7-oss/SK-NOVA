from datetime import datetime, timezone
from fastapi import Header, HTTPException
from . import db
from .security import digest_token
from .config import settings

def bearer(header):
    if not header or not header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    token = header[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Bearer token required")
    return token

def require_session(authorization: str | None = Header(default=None)):
    token = bearer(authorization)
    with db.connect() as c:
        row = c.execute("SELECT user_id,expires_at FROM sessions WHERE token_hash=?",
                        (digest_token(token),)).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid session")
    try:
        if datetime.fromisoformat(row["expires_at"]) <= datetime.now(timezone.utc):
            raise ValueError
    except ValueError:
        raise HTTPException(status_code=401, detail="Session expired")
    return row["user_id"]

def require_api_user(authorization: str | None = Header(default=None)):
    if not settings.auth_required:
        return None
    token = bearer(authorization)
    with db.connect() as c:
        row = c.execute("SELECT user_id FROM api_keys WHERE key_hash=? AND revoked_at IS NULL",
                        (digest_token(token),)).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid or revoked API key")
    return row["user_id"]
