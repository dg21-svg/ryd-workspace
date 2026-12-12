#!/usr/bin/env python3
import hashlib
import secrets
import os
from typing import Optional
from datetime import datetime, timedelta

SESSION_TIMEOUT = 86400  # 24 hours
DEFAULT_PASSWORD = os.environ.get('TAKEDOWN_PASSWORD', 'admin123')

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def verify_login(username: str, password: str) -> bool:
    """Verify credentials. Default user: 'admin'."""
    if username == 'admin' and password == DEFAULT_PASSWORD:
        return True
    return False

def create_session(username: str) -> str:
    """Create and store a session token in database."""
    from db import get_db
    token = secrets.token_urlsafe(32)
    now = datetime.utcnow().isoformat() + "Z"
    with get_db() as conn:
        conn.execute(
            "INSERT INTO session (token, username, created_at_utc) VALUES (?, ?, ?)",
            (token, username, now)
        )
        conn.commit()
    return token

def verify_session(token: Optional[str]) -> Optional[str]:
    """Verify session token and return username, or None if invalid."""
    if not token:
        return None

    from db import get_db
    cutoff = (datetime.utcnow() - timedelta(seconds=SESSION_TIMEOUT)).isoformat() + "Z"

    with get_db() as conn:
        # Clean up expired sessions
        conn.execute("DELETE FROM session WHERE created_at_utc < ?", (cutoff,))
        conn.commit()

        # Check if token is valid
        row = conn.execute(
            "SELECT username FROM session WHERE token = ?", (token,)
        ).fetchone()
        return row['username'] if row else None

def invalidate_session(token: str):
    """Remove a session token."""
    from db import get_db
    with get_db() as conn:
        conn.execute("DELETE FROM session WHERE token = ?", (token,))
        conn.commit()
