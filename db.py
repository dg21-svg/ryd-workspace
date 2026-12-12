import sqlite3
from contextlib import contextmanager
from typing import Optional
from security import validate_add_person, validate_add_identifier

DB_PATH = "takedown.db"

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def list_people(active_only=True, limit: int = 100, offset: int = 0):
    """List people with pagination."""
    if limit > 1000:
        limit = 1000
    if offset < 0:
        offset = 0

    with get_db() as conn:
        query = "SELECT * FROM person"
        if active_only:
            query += " WHERE active = 1"
        query += " ORDER BY created_at_utc DESC LIMIT ? OFFSET ?"
        return conn.execute(query, (limit, offset)).fetchall()

def list_brokers(limit: int = 100, offset: int = 0):
    """List brokers with pagination."""
    if limit > 1000:
        limit = 1000
    if offset < 0:
        offset = 0

    with get_db() as conn:
        return conn.execute("SELECT * FROM broker ORDER BY name LIMIT ? OFFSET ?", (limit, offset)).fetchall()

def list_listings(person_id: Optional[int] = None, limit: int = 100, offset: int = 0):
    """List listings with pagination."""
    if limit > 1000:
        limit = 1000
    if offset < 0:
        offset = 0

    with get_db() as conn:
        query = "SELECT l.*, p.legal_name, b.name as broker_name FROM listing l JOIN person p ON l.person_id = p.id LEFT JOIN broker b ON l.broker_id = b.id"
        if person_id:
            query += f" WHERE l.person_id = ?"
            return conn.execute(query + " ORDER BY l.id DESC LIMIT ? OFFSET ?", (person_id, limit, offset)).fetchall()
        else:
            return conn.execute(query + " ORDER BY l.id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()

def count_people(active_only: bool = True) -> int:
    """Count people (for pagination)."""
    with get_db() as conn:
        query = "SELECT COUNT(*) as cnt FROM person"
        if active_only:
            query += " WHERE active = 1"
        return conn.execute(query).fetchone()['cnt']

def count_brokers() -> int:
    """Count brokers (for pagination)."""
    with get_db() as conn:
        return conn.execute("SELECT COUNT(*) as cnt FROM broker").fetchone()['cnt']

def count_listings(person_id: Optional[int] = None) -> int:
    """Count listings (for pagination)."""
    with get_db() as conn:
        query = "SELECT COUNT(*) as cnt FROM listing"
        if person_id:
            query += f" WHERE person_id = ?"
            return conn.execute(query, (person_id,)).fetchone()['cnt']
        else:
            return conn.execute(query).fetchone()['cnt']

def get_person(person_id: int):
    with get_db() as conn:
        return conn.execute("SELECT * FROM person WHERE id = ?", (person_id,)).fetchone()

def add_person(legal_name: str, residency_country: str, residency_region: Optional[str] = None, timezone: str = "UTC"):
    # Validate inputs
    legal_name, residency_country, residency_region, timezone = validate_add_person(
        legal_name, residency_country, residency_region, timezone
    )

    with get_db() as conn:
        from datetime import datetime
        now = datetime.utcnow().isoformat() + "Z"
        cursor = conn.execute(
            "INSERT INTO person (legal_name, residency_country, residency_region, timezone, created_at_utc) VALUES (?, ?, ?, ?, ?)",
            (legal_name, residency_country, residency_region, timezone, now)
        )
        conn.commit()
        return cursor.lastrowid

def add_identifier(person_id: int, kind: str, value: str):
    # Validate inputs
    person_id, kind, value = validate_add_identifier(person_id, kind, value)

    with get_db() as conn:
        normalized = value.lower().strip()
        cursor = conn.execute(
            "INSERT INTO identifier (person_id, kind, value, normalized) VALUES (?, ?, ?, ?)",
            (person_id, kind, value, normalized)
        )
        conn.commit()
        return cursor.lastrowid

def update_listing_status(listing_id: int, status: str):
    with get_db() as conn:
        conn.execute("UPDATE listing SET status = ? WHERE id = ?", (status, listing_id))
        conn.commit()

def optimize_indexes():
    """Create indexes for common queries (call once after DB setup)."""
    with get_db() as conn:
        try:
            # Indexes already exist in schema (see setup.py), but can add more here
            conn.execute("CREATE INDEX IF NOT EXISTS idx_identifier_person ON identifier(person_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_identifier_kind ON identifier(kind)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_listing_person ON listing(person_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_listing_broker ON listing(broker_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_listing_url ON listing(url)")
            conn.commit()
        except Exception:
            pass  # Indexes may already exist

def get_summary(person_id: int):
    with get_db() as conn:
        person = conn.execute("SELECT * FROM person WHERE id = ?", (person_id,)).fetchone()
        identifiers = conn.execute("SELECT * FROM identifier WHERE person_id = ?", (person_id,)).fetchall()
        listings = conn.execute("SELECT l.*, b.name as broker_name FROM listing l LEFT JOIN broker b ON l.broker_id = b.id WHERE l.person_id = ?", (person_id,)).fetchall()
        resolved = conn.execute("SELECT COUNT(*) as cnt FROM listing WHERE person_id = ? AND status = 'resolved'", (person_id,)).fetchone()
        return {
            "person": person,
            "identifiers": identifiers,
            "listings_total": len(listings),
            "listings_resolved": resolved["cnt"],
            "listings": listings
        }
