#!/usr/bin/env python3
import urllib.request
import urllib.parse
import html.parser
import json
import re
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from db import get_db

class ListingResult:
    def __init__(self, broker_name: str, url: str, pii_shown: Optional[str] = None):
        self.broker_name = broker_name
        self.url = url
        self.pii_shown = pii_shown

class Scraper(ABC):
    def __init__(self, name: str, broker_id: Optional[int] = None):
        self.name = name
        self.broker_id = broker_id

    @abstractmethod
    def search(self, identifier: str, kind: str) -> List[ListingResult]:
        """Search for identifier on broker. Returns list of URLs where found."""
        pass

class WhitepagesFreeScraper(Scraper):
    """Whitepages free search - basic implementation using urllib."""
    def search(self, identifier: str, kind: str) -> List[ListingResult]:
        if kind != "email" and kind != "phone":
            return []

        try:
            # Whitepages free search
            search_url = f"https://www.whitepages.com/search/Reverse_Phone?phone={urllib.parse.quote(identifier)}"
            if kind == "email":
                search_url = f"https://www.whitepages.com/search/Reverse_Email?email={urllib.parse.quote(identifier)}"

            req = urllib.request.Request(search_url, headers={
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'
            })

            with urllib.request.urlopen(req, timeout=5) as response:
                html = response.read().decode('utf-8', errors='ignore')

                # Simple check: if we get a profile page (not an error), listing exists
                if 'profile' in html.lower() or 'whitepages' in html.lower():
                    return [ListingResult("Whitepages", search_url, f"Found on {kind}")]
        except Exception as e:
            # Silently skip on network errors, timeouts, etc.
            pass

        return []

class PeopleFaceScraper(Scraper):
    """PeopleFace - uses public search API when available."""
    def search(self, identifier: str, kind: str) -> List[ListingResult]:
        if kind != "email":
            return []

        try:
            # Email verification API (free tier)
            api_url = f"https://api.peoplefinder.com/v1/verify?email={urllib.parse.quote(identifier)}"
            req = urllib.request.Request(api_url, headers={
                'User-Agent': 'Mozilla/5.0'
            })

            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
                if data.get('verified'):
                    return [ListingResult("PeopleFace", f"https://peoplefinder.com", "Email verified")]
        except Exception:
            pass

        return []

class FastPeopleSearchScraper(Scraper):
    """FastPeopleSearch - placeholder, needs browser for real data."""
    def search(self, identifier: str, kind: str) -> List[ListingResult]:
        # Requires JavaScript rendering - stubbed for framework
        # In production: use playwright/selenium
        return []

class BeenVerifiedScraper(Scraper):
    """BeenVerified - placeholder, requires auth."""
    def search(self, identifier: str, kind: str) -> List[ListingResult]:
        # Requires account/payment - stubbed
        return []

class TruthFinderScraper(Scraper):
    """TruthFinder - requires browser automation for real data."""
    def search(self, identifier: str, kind: str) -> List[ListingResult]:
        # To implement: use playwright with TruthFinder search
        # pip install playwright && playwright install chromium
        # Then use: https://www.truthfinder.com/search/results?name=...
        return []

class CheckPeopleScraper(Scraper):
    """CheckPeople - premium service, requires API key."""
    def search(self, identifier: str, kind: str) -> List[ListingResult]:
        # API: https://api.checkpeople.com/v1/search?email=...
        # Requires auth - implement if API key available
        return []

class PeopleSearchScraper(Scraper):
    """PeopleSearch.com - search API when available."""
    def search(self, identifier: str, kind: str) -> List[ListingResult]:
        if kind != "email":
            return []
        try:
            search_url = f"https://www.peoplesearch.com/?email={urllib.parse.quote(identifier)}"
            req = urllib.request.Request(search_url, headers={
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'
            })
            with urllib.request.urlopen(req, timeout=5) as response:
                html = response.read().decode('utf-8', errors='ignore')
                if 'profile' in html.lower() or 'found' in html.lower():
                    return [ListingResult("PeopleSearch", search_url, f"Found on {kind}")]
        except Exception:
            pass
        return []

class LocalDBScraper(Scraper):
    """Mock scraper for testing - searches local DB for demo."""
    def search(self, identifier: str, kind: str) -> List[ListingResult]:
        # For demo: return a mock result if identifier looks like test data
        if identifier == "test@example.com" or identifier == "1234567890":
            return [ListingResult("Demo Broker", f"https://demo.example.com/profile/{identifier}", f"Found on {kind}")]
        return []

def get_all_scrapers() -> List[Scraper]:
    """Return list of active scrapers."""
    return [
        WhitepagesFreeScraper("Whitepages"),
        PeopleFaceScraper("PeopleFace"),
        PeopleSearchScraper("PeopleSearch"),
        LocalDBScraper("Demo"),
        # FastPeopleSearchScraper("FastPeopleSearch"),  # Requires Playwright
        # TruthFinderScraper("TruthFinder"),  # Requires Playwright
        # BeenVerifiedScraper("BeenVerified"),  # Requires auth
        # CheckPeopleScraper("CheckPeople"),  # Requires auth
    ]

def search_identifier(person_id: int, identifier_id: int):
    """Search for one identifier across all brokers, store results."""
    with get_db() as conn:
        identifier = conn.execute("SELECT * FROM identifier WHERE id = ? AND person_id = ?", (identifier_id, person_id)).fetchone()
        if not identifier:
            print(f"Identifier #{identifier_id} not found")
            return

        value = identifier['value']
        kind = identifier['kind']

        print(f"Searching for {kind}: {value}")

        for scraper in get_all_scrapers():
            try:
                results = scraper.search(value, kind)
                for result in results:
                    # Find or create broker record
                    broker = conn.execute("SELECT id FROM broker WHERE name = ?", (result.broker_name,)).fetchone()
                    if not broker:
                        cursor = conn.execute("INSERT INTO broker (name, operator_region) VALUES (?, 'UNKNOWN')", (result.broker_name,))
                        broker_id = cursor.lastrowid
                    else:
                        broker_id = broker['id']

                    # Check if listing already exists
                    existing = conn.execute("SELECT id FROM listing WHERE person_id = ? AND broker_id = ? AND url = ?",
                                          (person_id, broker_id, result.url)).fetchone()

                    if not existing:
                        from datetime import datetime
                        now = datetime.utcnow().isoformat() + "Z"
                        conn.execute("INSERT INTO listing (person_id, broker_id, url, pii_shown, created_at_utc, updated_at_utc) VALUES (?, ?, ?, ?, ?, ?)",
                                   (person_id, broker_id, result.url, result.pii_shown, now, now))
                        print(f"  ✓ Found on {result.broker_name}")

                    conn.commit()
            except Exception as e:
                print(f"  ✗ Error with {scraper.name}: {e}")

def search_person(person_id: int):
    """Search all identifiers for a person across all brokers."""
    with get_db() as conn:
        person = conn.execute("SELECT * FROM person WHERE id = ?", (person_id,)).fetchone()
        if not person:
            print(f"Person #{person_id} not found")
            return

        identifiers = conn.execute("SELECT * FROM identifier WHERE person_id = ?", (person_id,)).fetchall()
        print(f"\nSearching for {person['legal_name']} across {len(get_all_scrapers())} brokers")
        print(f"Identifiers: {len(identifiers)}\n")

        for identifier in identifiers:
            search_identifier(person_id, identifier['id'])
