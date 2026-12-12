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
    print(f"DEBUG: verify_login called with username='{username}', password matches: {password == DEFAULT_PASSWORD}", flush=True)
    if username == 'admin' and password == DEFAULT_PASSWORD:
        print(f"DEBUG: Login successful for {username}", flush=True)
        return True
    print(f"DEBUG: Login failed - username or password mismatch", flush=True)
    return False

def create_session(username: str) -> str:
    """Create and store a session token in database."""
    from db import get_db
    print(f"DEBUG: create_session called for username '{username}'", flush=True)
    token = secrets.token_urlsafe(32)
    now = datetime.utcnow().isoformat() + "Z"
    try:
        with get_db() as conn:
            print(f"DEBUG: Got DB connection, inserting session", flush=True)
            conn.execute(
                "INSERT INTO session (token, username, created_at_utc) VALUES (?, ?, ?)",
                (token, username, now)
            )
            print(f"DEBUG: Session insert executed, committing", flush=True)
            conn.commit()
            print(f"DEBUG: Session committed successfully", flush=True)
    except Exception as e:
        print(f"ERROR in create_session DB operation: {type(e).__name__}: {e}", flush=True)
        raise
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
