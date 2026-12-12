#!/usr/bin/env python3
"""Initialize takedown database with test data and brokers."""
import sqlite3
from datetime import datetime, timedelta
import sys

DB_PATH = "takedown.db"

BROKERS = [
    ("Whitepages", "NA", "https://www.whitepages.com/opt_out"),
    ("BeenVerified", "NA", "https://www.beenverified.com/f/optout"),
    ("PeopleFinder", "NA", "https://www.peoplefinder.com/opt-out"),
    ("FastPeopleSearch", "NA", "https://www.fastpeoplesearch.com/"),
    ("TrueCaller", "AS", "https://www.truecaller.com/unlist"),
    ("LinkedIn", "NA", "https://www.linkedin.com/"),
    ("Facebook", "NA", "https://www.facebook.com/"),
    ("Google", "NA", "https://accounts.google.com/"),
    ("Spokeo", "NA", "https://www.spokeo.com/optout"),
    ("Pipl", "EU", "https://pipl.com/"),
]

def init_db(interactive=True):
    """Create fresh database with schema."""
    if interactive and input(f"Reinitialize {DB_PATH}? (y/N): ").lower() != 'y':
        print("Cancelled.")
        return

    # Backup existing DB
    import os
    if os.path.exists(DB_PATH):
        backup = f"{DB_PATH}.backup"
        os.rename(DB_PATH, backup)
        print(f"Backed up to {backup}")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create tables
    cursor.execute("""
    CREATE TABLE person (
      id INTEGER PRIMARY KEY,
      legal_name TEXT NOT NULL,
      residency_country TEXT NOT NULL,
      residency_region TEXT,
      timezone TEXT NOT NULL DEFAULT 'UTC',
      cadence_hours INTEGER NOT NULL DEFAULT 168,
      anonymity_mode TEXT NOT NULL DEFAULT 'dedicated'
        CHECK (anonymity_mode IN ('dedicated', 'personal', 'max')),
      household_scope INTEGER NOT NULL DEFAULT 0,
      relationship TEXT NOT NULL DEFAULT 'self',
      consent_basis TEXT NOT NULL DEFAULT 'self',
      active INTEGER NOT NULL DEFAULT 1,
      drop_filed INTEGER NOT NULL DEFAULT 0,
      intake_complete INTEGER NOT NULL DEFAULT 0,
      created_at_utc TEXT NOT NULL,
      notes TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS identifier (
      id INTEGER PRIMARY KEY,
      person_id INTEGER NOT NULL REFERENCES person(id),
      kind TEXT NOT NULL,
      value TEXT NOT NULL,
      normalized TEXT NOT NULL,
      scan INTEGER NOT NULL DEFAULT 1,
      notes TEXT,
      UNIQUE (person_id, kind, normalized)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS config (
      key TEXT PRIMARY KEY,
      value TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS session (
      token TEXT PRIMARY KEY,
      username TEXT NOT NULL,
      created_at_utc TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS broker (
      id INTEGER PRIMARY KEY,
      name TEXT NOT NULL UNIQUE,
      family TEXT,
      optout_url TEXT,
      channel TEXT,
      operator_region TEXT NOT NULL DEFAULT 'UNKNOWN'
        CHECK (operator_region IN ('NA', 'SA', 'EU', 'AF', 'AS', 'OC', 'UNKNOWN')),
      notes TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS listing (
      id INTEGER PRIMARY KEY,
      person_id INTEGER NOT NULL REFERENCES person(id),
      broker_id INTEGER REFERENCES broker(id),
      url TEXT NOT NULL,
      found_via TEXT,
      pii_shown TEXT,
      status TEXT NOT NULL DEFAULT 'found'
        CHECK (status IN (
          'found', 'filed', 'pending_verify', 'pending_drop',
          'gone', 'leftover', 'blocked'
        )),
      email_used TEXT,
      request_id TEXT,
      created_at_utc TEXT NOT NULL,
      updated_at_utc TEXT NOT NULL,
      UNIQUE (person_id, url)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS listing_status_event (
      id INTEGER PRIMARY KEY,
      listing_id INTEGER NOT NULL REFERENCES listing(id),
      status TEXT NOT NULL,
      occurred_at_utc TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TRIGGER IF NOT EXISTS listing_status_insert
    AFTER INSERT ON listing
    BEGIN
      INSERT INTO listing_status_event (listing_id, status, occurred_at_utc)
      VALUES (NEW.id, NEW.status, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
    END
    """)

    cursor.execute("""
    CREATE TRIGGER IF NOT EXISTS listing_status_update
    AFTER UPDATE OF status ON listing
    WHEN NEW.status != OLD.status
    BEGIN
      INSERT INTO listing_status_event (listing_id, status, occurred_at_utc)
      VALUES (NEW.id, NEW.status, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
    END
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_listing_status ON listing(person_id, status)
    """)

    conn.commit()
    print("✓ Database initialized")

    return conn

def add_brokers(conn):
    """Add known brokers to database."""
    cursor = conn.cursor()

    for name, region, optout_url in BROKERS:
        try:
            cursor.execute(
                "INSERT INTO broker (name, operator_region, optout_url) VALUES (?, ?, ?)",
                (name, region, optout_url)
            )
        except sqlite3.IntegrityError:
            pass  # Already exists

    conn.commit()
    print(f"✓ Added {len(BROKERS)} brokers")

def add_test_people(conn):
    """Add test people with identifiers."""
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat() + "Z"

    test_people = [
        ("David Green", "CA", "MB", "America/Chicago"),
        ("Alice Smith", "US", "NY", "America/New_York"),
        ("Bob Johnson", "GB", "England", "Europe/London"),
    ]

    for name, country, region, tz in test_people:
        cursor.execute(
            "INSERT INTO person (legal_name, residency_country, residency_region, timezone, created_at_utc) VALUES (?, ?, ?, ?, ?)",
            (name, country, region, tz, now)
        )
        person_id = cursor.lastrowid

        # Add sample identifiers
        identifiers = [
            ("email", f"{name.lower().replace(' ', '.')}@example.com"),
            ("phone", f"+1{200+person_id}5551234"),
            ("name", name),
        ]

        for kind, value in identifiers:
            normalized = value.lower().strip()
            try:
                cursor.execute(
                    "INSERT INTO identifier (person_id, kind, value, normalized) VALUES (?, ?, ?, ?)",
                    (person_id, kind, value, normalized)
                )
            except sqlite3.IntegrityError:
                pass

    conn.commit()
    print(f"✓ Added {len(test_people)} test people with identifiers")

def add_sample_listings(conn):
    """Add sample listings for demo."""
    cursor = conn.cursor()
    now = datetime.utcnow().isoformat() + "Z"
    week_ago = (datetime.utcnow() - timedelta(days=7)).isoformat() + "Z"

    listings = [
        (1, 1, "https://www.whitepages.com/person/David+Green", "found", "David+Green"),
        (1, 2, "https://www.beenverified.com/people/David-Green", "filed", "David+Green"),
        (2, 3, "https://www.peoplefinder.com/person/Alice-Smith", "gone", "Alice Smith"),
        (2, 1, "https://www.whitepages.com/person/Alice+Smith", "pending_drop", "Alice+Smith"),
        (3, 4, "https://www.fastpeoplesearch.com/person/Bob-Johnson", "found", "Bob Johnson"),
    ]

    for person_id, broker_id, url, status, pii_shown in listings:
        try:
            created = week_ago if status == "gone" else now
            cursor.execute(
                "INSERT INTO listing (person_id, broker_id, url, pii_shown, status, created_at_utc, updated_at_utc) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (person_id, broker_id, url, pii_shown, status, created, now)
            )
        except sqlite3.IntegrityError:
            pass

    conn.commit()
    print(f"✓ Added {len(listings)} sample listings")

def show_summary(conn):
    """Show database summary."""
    cursor = conn.cursor()

    people = cursor.execute("SELECT COUNT(*) as cnt FROM person").fetchone()[0]
    identifiers = cursor.execute("SELECT COUNT(*) as cnt FROM identifier").fetchone()[0]
    brokers = cursor.execute("SELECT COUNT(*) as cnt FROM broker").fetchone()[0]
    listings = cursor.execute("SELECT COUNT(*) as cnt FROM listing").fetchone()[0]

    print(f"\n📊 Database summary:")
    print(f"   People: {people}")
    print(f"   Identifiers: {identifiers}")
    print(f"   Brokers: {brokers}")
    print(f"   Listings: {listings}")

def init_db_silent():
    """Initialize database non-interactively (for Docker startup)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create tables (IF NOT EXISTS to handle partial databases)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS person (
      id INTEGER PRIMARY KEY,
      legal_name TEXT NOT NULL,
      residency_country TEXT NOT NULL,
      residency_region TEXT,
      timezone TEXT NOT NULL DEFAULT 'UTC',
      cadence_hours INTEGER NOT NULL DEFAULT 168,
      anonymity_mode TEXT NOT NULL DEFAULT 'dedicated'
        CHECK (anonymity_mode IN ('dedicated', 'personal', 'max')),
      household_scope INTEGER NOT NULL DEFAULT 0,
      relationship TEXT NOT NULL DEFAULT 'self',
      consent_basis TEXT NOT NULL DEFAULT 'self',
      active INTEGER NOT NULL DEFAULT 1,
      drop_filed INTEGER NOT NULL DEFAULT 0,
      intake_complete INTEGER NOT NULL DEFAULT 0,
      created_at_utc TEXT NOT NULL,
      notes TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS identifier (
      id INTEGER PRIMARY KEY,
      person_id INTEGER NOT NULL REFERENCES person(id),
      kind TEXT NOT NULL,
      value TEXT NOT NULL,
      normalized TEXT NOT NULL,
      scan INTEGER NOT NULL DEFAULT 1,
      notes TEXT,
      UNIQUE (person_id, kind, normalized)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS config (
      key TEXT PRIMARY KEY,
      value TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS session (
      token TEXT PRIMARY KEY,
      username TEXT NOT NULL,
      created_at_utc TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS broker (
      id INTEGER PRIMARY KEY,
      name TEXT NOT NULL UNIQUE,
      family TEXT,
      optout_url TEXT,
      channel TEXT,
      operator_region TEXT NOT NULL DEFAULT 'UNKNOWN'
        CHECK (operator_region IN ('NA', 'SA', 'EU', 'AF', 'AS', 'OC', 'UNKNOWN')),
      notes TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS listing (
      id INTEGER PRIMARY KEY,
      person_id INTEGER NOT NULL REFERENCES person(id),
      broker_id INTEGER REFERENCES broker(id),
      url TEXT NOT NULL,
      found_via TEXT,
      pii_shown TEXT,
      status TEXT NOT NULL DEFAULT 'found'
        CHECK (status IN (
          'found', 'filed', 'pending_verify', 'pending_drop',
          'gone', 'leftover', 'blocked'
        )),
      email_used TEXT,
      request_id TEXT,
      created_at_utc TEXT NOT NULL,
      updated_at_utc TEXT NOT NULL,
      UNIQUE (person_id, url)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS listing_status_event (
      id INTEGER PRIMARY KEY,
      listing_id INTEGER NOT NULL REFERENCES listing(id),
      status TEXT NOT NULL,
      occurred_at_utc TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TRIGGER IF NOT EXISTS listing_status_insert
    AFTER INSERT ON listing
    BEGIN
      INSERT INTO listing_status_event (listing_id, status, occurred_at_utc)
      VALUES (NEW.id, NEW.status, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
    END
    """)

    cursor.execute("""
    CREATE TRIGGER IF NOT EXISTS listing_status_update
    AFTER UPDATE OF status ON listing
    WHEN NEW.status != OLD.status
    BEGIN
      INSERT INTO listing_status_event (listing_id, status, occurred_at_utc)
      VALUES (NEW.id, NEW.status, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
    END
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_listing_status ON listing(person_id, status)
    """)

    conn.commit()
    conn.close()
    print("✓ Database initialized")

if __name__ == '__main__':
    try:
        conn = init_db(interactive=True)
        if conn:
            add_brokers(conn)
            add_test_people(conn)
            add_sample_listings(conn)
            show_summary(conn)
            conn.close()
        print("\n✓ Setup complete! Run: python3 cli.py --help")
    except Exception as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        sys.exit(1)
