#!/usr/bin/env python3
import csv
from io import StringIO
from datetime import datetime
from db import get_db

def report_person_summary(person_id: int) -> str:
    """Generate text summary report for a person."""
    with get_db() as conn:
        person = conn.execute("SELECT * FROM person WHERE id = ?", (person_id,)).fetchone()
        if not person:
            return f"Person #{person_id} not found"

        identifiers = conn.execute("SELECT * FROM identifier WHERE person_id = ?", (person_id,)).fetchall()
        listings = conn.execute("SELECT l.*, b.name as broker_name FROM listing l LEFT JOIN broker b ON l.broker_id = b.id WHERE l.person_id = ?", (person_id,)).fetchall()

        status_counts = conn.execute("""
            SELECT status, COUNT(*) as cnt FROM listing
            WHERE person_id = ?
            GROUP BY status
        """, (person_id,)).fetchall()

        status_map = {row['status']: row['cnt'] for row in status_counts}

        lines = []
        lines.append(f"=== TAKEDOWN REPORT: {person['legal_name']} ===\n")
        lines.append(f"Generated: {datetime.utcnow().isoformat()}Z")
        lines.append(f"Person ID: {person['id']}")
        lines.append(f"Location: {person['residency_region']}, {person['residency_country']}")
        lines.append(f"Privacy Mode: {person['anonymity_mode']}")
        lines.append(f"Status: {'ACTIVE' if person['active'] else 'INACTIVE'}\n")

        lines.append(f"IDENTIFIERS ({len(identifiers)})")
        for ident in identifiers:
            lines.append(f"  • {ident['kind'].upper()}: {ident['value']}")
        lines.append("")

        lines.append(f"LISTINGS ({len(listings)} total)")
        lines.append(f"  Found: {status_map.get('found', 0)}")
        lines.append(f"  Resolved: {status_map.get('gone', 0)}")
        lines.append(f"  Pending: {status_map.get('pending_drop', 0) + status_map.get('pending_verify', 0)}\n")

        if listings:
            lines.append("LOCATIONS:")
            for listing in listings:
                status_symbol = "✓" if listing['status'] == 'gone' else "⚠" if listing['status'] == 'pending_drop' else "✗"
                lines.append(f"  {status_symbol} [{listing['status']}] {listing['broker_name'] or 'Unknown'}")
                lines.append(f"      {listing['url']}")
                if listing['pii_shown']:
                    lines.append(f"      PII: {listing['pii_shown']}")
                lines.append("")

        return "\n".join(lines)

def report_broker_coverage() -> str:
    """Report which brokers have listings and coverage stats."""
    with get_db() as conn:
        brokers = conn.execute("""
            SELECT b.id, b.name, b.operator_region, COUNT(l.id) as listing_count
            FROM broker b
            LEFT JOIN listing l ON b.id = l.broker_id
            GROUP BY b.id
            ORDER BY listing_count DESC
        """).fetchall()

        lines = []
        lines.append("=== DATA BROKER COVERAGE ===\n")
        lines.append(f"Generated: {datetime.utcnow().isoformat()}Z")
        lines.append(f"Total Brokers: {len(brokers)}\n")

        total_listings = 0
        for broker in brokers:
            if broker['listing_count'] > 0:
                lines.append(f"• {broker['name']} ({broker['operator_region']})")
                lines.append(f"  Listings: {broker['listing_count']}")
                total_listings += broker['listing_count']

        lines.append(f"\nTotal Listings: {total_listings}")

        return "\n".join(lines)

def report_identifier_status() -> str:
    """Report which identifier types appear on which brokers."""
    with get_db() as conn:
        data = conn.execute("""
            SELECT i.kind, b.name as broker_name, COUNT(DISTINCT i.person_id) as person_count
            FROM identifier i
            JOIN listing l ON i.person_id = l.person_id
            JOIN broker b ON l.broker_id = b.id
            GROUP BY i.kind, b.name
            ORDER BY i.kind, person_count DESC
        """).fetchall()

        lines = []
        lines.append("=== IDENTIFIER EXPOSURE ===\n")
        lines.append(f"Generated: {datetime.utcnow().isoformat()}Z\n")

        current_kind = None
        for row in data:
            if row['kind'] != current_kind:
                current_kind = row['kind']
                lines.append(f"{current_kind.upper()}:")
            lines.append(f"  • {row['broker_name']}: {row['person_count']} people")

        return "\n".join(lines)

def report_csv_listings(person_id: int = None) -> str:
    """Export listings as CSV."""
    with get_db() as conn:
        query = """
            SELECT
                p.legal_name, p.residency_country, p.anonymity_mode,
                b.name as broker_name, l.url, l.status, l.pii_shown,
                l.created_at_utc, l.updated_at_utc
            FROM listing l
            JOIN person p ON l.person_id = p.id
            LEFT JOIN broker b ON l.broker_id = b.id
        """
        params = ()

        if person_id:
            query += " WHERE p.id = ?"
            params = (person_id,)

        query += " ORDER BY l.created_at_utc DESC"

        listings = conn.execute(query, params).fetchall()

        output = StringIO()
        if listings:
            writer = csv.DictWriter(output, fieldnames=[
                'Name', 'Country', 'Mode', 'Broker', 'URL', 'Status', 'PII', 'Found', 'Updated'
            ])
            writer.writeheader()

            for listing in listings:
                writer.writerow({
                    'Name': listing['legal_name'],
                    'Country': listing['residency_country'],
                    'Mode': listing['anonymity_mode'],
                    'Broker': listing['broker_name'] or 'Unknown',
                    'URL': listing['url'],
                    'Status': listing['status'],
                    'PII': listing['pii_shown'] or '',
                    'Found': listing['created_at_utc'],
                    'Updated': listing['updated_at_utc'],
                })

        return output.getvalue()

def report_action_items() -> str:
    """Report pending actions (unresolved listings by person)."""
    with get_db() as conn:
        data = conn.execute("""
            SELECT
                p.id, p.legal_name,
                COUNT(CASE WHEN l.status IN ('found', 'pending_verify') THEN 1 END) as pending,
                COUNT(CASE WHEN l.status = 'pending_drop' THEN 1 END) as filed
            FROM person p
            LEFT JOIN listing l ON p.id = l.person_id
            WHERE p.active = 1
            GROUP BY p.id
            HAVING pending > 0 OR filed > 0
            ORDER BY pending DESC, filed DESC
        """).fetchall()

        lines = []
        lines.append("=== ACTION ITEMS ===\n")
        lines.append(f"Generated: {datetime.utcnow().isoformat()}Z\n")

        if not data:
            lines.append("No pending actions!")
        else:
            for row in data:
                lines.append(f"• {row['legal_name']} (ID: {row['id']})")
                if row['pending'] > 0:
                    lines.append(f"  ⚠ {row['pending']} listings need review/filing")
                if row['filed'] > 0:
                    lines.append(f"  ⏳ {row['filed']} takedowns filed, pending verification")
                lines.append("")

        return "\n".join(lines)
