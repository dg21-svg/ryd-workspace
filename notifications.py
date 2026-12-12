#!/usr/bin/env python3
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from db import get_db

SMTP_SERVER = os.getenv('NOTIFICATIONS_SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('NOTIFICATIONS_SMTP_PORT', '587'))
SMTP_USER = os.getenv('NOTIFICATIONS_SMTP_USER', '')
SMTP_PASSWORD = os.getenv('NOTIFICATIONS_SMTP_PASSWORD', '')
ALERT_EMAIL = os.getenv('NOTIFICATIONS_ALERT_EMAIL', '')

def send_email(subject, body, recipient=None):
    """Send email notification. Returns True if sent, False if config missing."""
    if not SMTP_USER or not SMTP_PASSWORD or not (recipient or ALERT_EMAIL):
        return False

    to_addr = recipient or ALERT_EMAIL
    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_USER
        msg['To'] = to_addr
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"Email notification failed: {e}")
        return False

def notify_listing_resolved(person_name, broker_name, listing_url):
    """Send notification when listing is resolved (removed)."""
    subject = f"✓ Listing Resolved: {person_name} @ {broker_name}"
    body = f"""Your listing has been resolved:

Person: {person_name}
Broker: {broker_name}
URL: {listing_url}

Status: GONE ✓
"""
    return send_email(subject, body)

def notify_listing_found(person_name, broker_name, listing_url):
    """Send notification when new listing is found."""
    subject = f"⚠ New Listing Found: {person_name} @ {broker_name}"
    body = f"""A new listing has been found:

Person: {person_name}
Broker: {broker_name}
URL: {listing_url}

Recommended Action: Review and request takedown
"""
    return send_email(subject, body)

def notify_scan_complete(person_name, listings_found, listings_resolved):
    """Send notification when scan completes."""
    subject = f"Scan Complete: {person_name}"
    body = f"""Scan completed for {person_name}:

New Listings Found: {listings_found}
Listings Resolved: {listings_resolved}

Log in to Takedown Tracker to review and take action.
"""
    return send_email(subject, body)

def notify_summary():
    """Send daily/weekly summary of all activity."""
    with get_db() as conn:
        found_count = conn.execute("SELECT COUNT(*) as cnt FROM listing WHERE status = 'found'").fetchone()['cnt']
        resolved_count = conn.execute("SELECT COUNT(*) as cnt FROM listing WHERE status = 'gone'").fetchone()['cnt']
        pending_count = conn.execute("SELECT COUNT(*) as cnt FROM listing WHERE status = 'pending'").fetchone()['cnt']

    subject = "Takedown Tracker Summary"
    body = f"""Takedown Tracker Summary:

Found Listings: {found_count}
Resolved: {resolved_count}
Pending: {pending_count}

Log in to review pending actions.
"""
    return send_email(subject, body)
