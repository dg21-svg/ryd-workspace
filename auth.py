#!/usr/bin/env python3
import hashlib
import secrets
import time
import os
from typing import Optional

SESSIONS = {}  # token -> (username, created_at)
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
    """Create and store a session token."""
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = (username, time.time())
    return token

def verify_session(token: Optional[str]) -> Optional[str]:
    """Verify session token and return username, or None if invalid."""
    if not token or token not in SESSIONS:
        return None
    username, created_at = SESSIONS[token]
    if time.time() - created_at > SESSION_TIMEOUT:
        del SESSIONS[token]
        return None
    return username

def invalidate_session(token: str):
    """Remove a session token."""
    if token in SESSIONS:
        del SESSIONS[token]
