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

def list_people(active_only=True):
    with get_db() as conn:
        query = "SELECT * FROM person"
        if active_only:
            query += " WHERE active = 1"
        query += " ORDER BY created_at_utc DESC"
        return conn.execute(query).fetchall()

def list_brokers():
    with get_db() as conn:
        return conn.execute("SELECT * FROM broker ORDER BY name").fetchall()

def list_listings(person_id: Optional[int] = None):
    with get_db() as conn:
        query = "SELECT l.*, p.legal_name, b.name as broker_name FROM listing l JOIN person p ON l.person_id = p.id LEFT JOIN broker b ON l.broker_id = b.id"
        if person_id:
            query += f" WHERE l.person_id = {person_id}"
        query += " ORDER BY l.id DESC"
        return conn.execute(query).fetchall()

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
