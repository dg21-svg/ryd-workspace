#!/usr/bin/env python3
"""Background scanner for automated listing discovery."""
import time
import threading
from datetime import datetime, timedelta
from db import get_db
from scraper import search_person
from notifications import notify_listing_found

class AutoScanner:
    def __init__(self, interval_minutes=60):
        self.interval = interval_minutes * 60  # Convert to seconds
        self.running = False
        self.thread = None
        self.last_scan = {}

    def start(self):
        """Start background scanner."""
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._scan_loop, daemon=True)
        self.thread.start()
        print(f"🔄 Auto-scanner started (interval: {self.interval//60} minutes)")

    def stop(self):
        """Stop background scanner."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        print("🛑 Auto-scanner stopped")

    def _scan_loop(self):
        """Main scan loop."""
        while self.running:
            try:
                self._scan_all_people()
            except Exception as e:
                print(f"❌ Scan error: {e}")
            time.sleep(self.interval)

    def _scan_all_people(self):
        """Scan all active people for listings."""
        with get_db() as conn:
            people = conn.execute(
                "SELECT id, legal_name FROM person WHERE active = 1 ORDER BY last_scanned_utc"
            ).fetchall()

        if not people:
            return

        print(f"\n📡 Starting scan of {len(people)} people at {datetime.utcnow().isoformat()}Z")

        for person in people:
            try:
                self._scan_person(person['id'], person['legal_name'])
                time.sleep(0.5)  # Rate limit
            except Exception as e:
                print(f"⚠️  Error scanning {person['legal_name']}: {e}")

        print(f"✓ Scan batch complete\n")

    def _scan_person(self, person_id, name):
        """Scan a single person."""
        with get_db() as conn:
            identifiers = conn.execute(
                "SELECT kind, value FROM identifier WHERE person_id = ?",
                (person_id,)
            ).fetchall()

        if not identifiers:
            return

        # Search across brokers
        for ident in identifiers:
            try:
                results = search_person(ident['value'], ident['kind'])

                # Store new listings
                with get_db() as conn:
                    for result in results:
                        # Check if listing exists
                        exists = conn.execute(
                            "SELECT id FROM listing WHERE person_id = ? AND broker = ? AND url = ?",
                            (person_id, result.get('broker', 'Unknown'), result.get('url', ''))
                        ).fetchone()

                        if not exists:
                            conn.execute(
                                """INSERT INTO listing
                                   (person_id, broker, url, found_date_utc)
                                   VALUES (?, ?, ?, ?)""",
                                (person_id, result.get('broker', 'Unknown'),
                                 result.get('url', ''), datetime.utcnow().isoformat() + 'Z')
                            )
                            print(f"  ✓ Found: {result.get('broker')} - {name}")
                            notify_listing_found(name, result.get('broker', 'Unknown'), result.get('url', ''))

                    # Update last scanned
                    conn.execute(
                        "UPDATE person SET last_scanned_utc = ? WHERE id = ?",
                        (datetime.utcnow().isoformat() + 'Z', person_id)
                    )
                    conn.commit()
            except Exception as e:
                pass  # Silent on individual search failures

def run_scanner(interval=60, duration=None):
    """Run scanner in foreground (for Docker)."""
    scanner = AutoScanner(interval_minutes=interval)
    scanner.start()

    try:
        if duration:
            time.sleep(duration)
        else:
            # Run indefinitely
            while True:
                time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        scanner.stop()

if __name__ == '__main__':
    # Run scanner every 60 minutes
    run_scanner(interval=60)
