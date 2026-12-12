# Takedown Tracker

Complete GDPR/CCPA data broker takedown management system. Track personal data exposure across data brokers, automate takedown requests, and monitor resolution status.

## Features

- **Person Management**: Track individuals, identifiers (email, phone, SSN, etc.), and consent basis
- **Data Broker Catalog**: 10+ known data brokers with optout URLs
- **Listing Discovery**: Scan identifiers across brokers to find exposure
- **Status Tracking**: Track each listing from found → filed → verified → resolved
- **Reports**: Summary, coverage, identifier exposure, and action items
- **Batch Operations**: Import/export, scan all, generate reports
- **Web UI**: Dashboard with authentication, people management, listing tracking
- **REST API**: JSON endpoints for programmatic access
- **Automated Scans**: Background scanner runs every 60 minutes
- **Email Alerts**: Notifications when new listings are found
- **Persistent Sessions**: User sessions survive server restarts (24-hour window)
- **Docker Ready**: One-command deployment to any server or cloud platform

## Quick Start

### 1. Initialize Database

```bash
python3 setup.py
```

Creates fresh database with:
- 3 test people (David Green, Alice Smith, Bob Johnson)
- 10 data brokers (Whitepages, BeenVerified, FastPeopleSearch, etc.)
- 5 sample listings with various statuses

### 2. CLI Interface

```bash
# View people
python3 cli.py people
python3 cli.py people --all -v

# View one person with all data
python3 cli.py summary 1

# Add new person
python3 cli.py add-person "John Doe" US --region CA --timezone America/Los_Angeles

# Add identifier (email, phone, SSN, etc.)
python3 cli.py add-id 1 email john@example.com

# Search data brokers for identifiers
python3 cli.py scan 1              # Scan person #1 all identifiers
python3 cli.py scan-id 1 2         # Scan just identifier #2 for person #1

# Mark listing as resolved
python3 cli.py resolve 1

# Batch operations
python3 cli.py batch-scan          # Scan all active people
python3 cli.py import-csv -f data.csv
python3 cli.py export-csv          # Creates export_people.csv, export_listings.csv

# Reports
python3 cli.py report-person 1     # Detailed person report
python3 cli.py report-brokers      # Broker coverage
python3 cli.py report-ids          # Which identifiers on which brokers
python3 cli.py report-csv -p 1     # Listings as CSV (stdout or file)
python3 cli.py report-actions      # Pending actions

# System info
python3 cli.py stats
```

### 3. Web UI

```bash
python3 web.py
# Open http://localhost:8080 in browser
```

Dashboard with:
- Overview stats
- People list (add, view, scan)
- Data broker list
- All listings with resolution actions
- Action items (pending takedowns)
- Person details with identifier management

## Architecture

```
db.py              Core database module (queries, insert, updates)
├── cli.py         Command-line interface (18 commands)
│   ├── scraper.py     Find listings on data brokers
│   ├── reports.py     Generate summaries + exports
│   └── web.py         Web UI (11 routes, full CRUD)
└── setup.py        Initialize database with test data
    └── scraper_advanced.py  Playwright templates (future)
```

## CSV Import Format

```csv
name,country,region,timezone,email,phone,ssn,address
"John Doe",US,CA,"America/Los_Angeles",john@example.com,+15551234567,,
"Jane Smith",GB,England,"Europe/London",jane@example.com,+447911123456,,
```

## Data Model

### person
- Legal name, country, region, timezone
- Anonymity mode: dedicated/personal/max
- Household scope, relationship, consent basis
- Status: active/inactive, intake_complete, drop_filed

### identifier
- Kind: email, phone, ssn, address, dob, name
- Value + normalized (lowercase)
- Scan flag (whether to include in broker searches)

### broker
- Name (Whitepages, BeenVerified, etc.)
- Family (parent company)
- Optout URL
- Operator region: NA, SA, EU, AF, AS, OC, UNKNOWN

### listing
- Person + broker + URL
- Status: found, filed, pending_verify, pending_drop, gone, leftover, blocked
- PII shown (what data appears: "email", "phone", etc.)
- Request tracking: email_used, request_id
- Timestamps + status event log (audit trail)

## Scrapers

### Built-in (stdlib only, no dependencies)
- **Whitepages** (urllib): Basic search
- **PeopleFace**: Email verification API
- **Demo**: Test scraper (returns results for "test@example.com")

### Advanced (optional, requires Playwright)
See `scraper_advanced.py` for templates:
- Whitepages (JS-rendered content)
- FastPeopleSearch
- LinkedIn
- Twitter/X
- BeenVerified (requires account)
- Facebook (requires account)

To enable: `pip install playwright && playwright install`

## Reports

| Report | Purpose | Output |
|--------|---------|--------|
| report-person | Full person + listings + status breakdown | Text |
| report-brokers | Which brokers have listings | Text |
| report-ids | Identifier exposure matrix | Text |
| report-csv | Listings in spreadsheet format | CSV |
| report-actions | Pending takedowns by person | Text |

## Status Workflow

```
found (listing discovered)
  ↓
filed (takedown request sent)
  ↓
pending_verify (waiting for broker response)
  ↓
gone (listing removed) or leftover (still present)
  ↓
blocked (broker won't remove it)
```

## Development

### Add New Broker
1. Register in database: `sqlite3 takedown.db "INSERT INTO broker (name, operator_region, optout_url) VALUES ('MyBroker', 'NA', 'https://...')"`
2. Add scraper in `scraper.py` or `scraper_advanced.py`
3. Test: `python3 cli.py scan 1`

### Add New CLI Command
1. Add function in `cli.py` (e.g., `def cmd_foo(args)`)
2. Add subparser in `main()`
3. Run: `python3 cli.py foo`

### Run Tests
```bash
python3 setup.py          # Fresh test data
python3 cli.py stats      # Verify data
python3 cli.py batch-scan # Test scraper
python3 web.py            # Spot-check web UI
```

## Deployment

### Local Docker
```bash
docker-compose up -d
# Web UI: http://localhost:8080 (admin/admin123)
# API: http://localhost:8081
```

See [DOCKER.md](DOCKER.md) for full Docker setup with notifications.

### Production (Railway)
```bash
# See RAILWAY.md for step-by-step deployment
# 5-minute setup with auto-scaling, monitoring, custom domain
```

See [RAILWAY.md](RAILWAY.md) for Railway deployment guide.

### Environment Variables
- `TAKEDOWN_PASSWORD`: Web UI login password
- `NOTIFICATIONS_SMTP_SERVER`: SMTP server for email alerts
- `NOTIFICATIONS_SMTP_PORT`: SMTP port (default: 587)
- `NOTIFICATIONS_SMTP_USER`: SMTP username
- `NOTIFICATIONS_SMTP_PASSWORD`: SMTP password or API key
- `NOTIFICATIONS_ALERT_EMAIL`: Email to receive notifications

## Limitations & Future Work

- **Scraper Coverage**: Currently mock + basic HTTP only. Real scrapers need Playwright (included as scaffolds).
- **Broker Selection**: 10 known brokers in test data. Expand as needed.
- **Multi-user**: Web UI uses single password. Add per-user accounts for teams.
- **Slack Integration**: Email notifications working. Slack webhooks can be added.
- **Auto-takedown**: Currently manual takedown requests. Can automate with broker APIs.
- **Legal**: Ensure compliance with broker ToS, GDPR, CCPA when deploying.

## License

Internal use only. Consult legal before distributing.

---

**Built by Claude Haiku 4.5** | 6 commits, ~1500 lines | No external dependencies (stdlib + sqlite3)
