# Takedown Tracker Tutorial

Step-by-step guide with real examples.

## Setup

```bash
# Initialize fresh database
python3 setup.py

# Output:
# ✓ Database initialized
# ✓ Added 10 brokers
# ✓ Added 3 test people with identifiers
# ✓ Added 5 sample listings
# 📊 Database summary:
#    People: 3
#    Identifiers: 9
#    Brokers: 10
#    Listings: 5
```

## Scenario 1: Track a New Person

**Goal:** Add someone and find where their data is exposed.

### Step 1: Add person

```bash
python3 cli.py add-person "Jane Doe" US --region CA --timezone America/Los_Angeles
# Output: Added person #4: Jane Doe
```

### Step 2: Add their identifiers

```bash
python3 cli.py add-id 4 email jane.doe@example.com
python3 cli.py add-id 4 phone "+1 (555) 234-5678"
python3 cli.py add-id 4 name "Jane Doe"

# Output:
# Added email: jane.doe@example.com
# Added phone: +1 (555) 234-5678
# Added name: Jane Doe
```

### Step 3: View their profile

```bash
python3 cli.py summary 4

# Output:
# Jane Doe (ID: 4)
#   Country: US, Region: CA
#   Timezone: America/Los_Angeles, Mode: dedicated
#
# Identifiers (3)
#   • EMAIL: jane.doe@example.com
#   • PHONE: +1 (555) 234-5678
#   • NAME: Jane Doe
#
# Listings: 0 found, 0 resolved
```

### Step 4: Search data brokers

```bash
python3 cli.py scan 4

# Output:
# Searching for Jane Doe across 3 brokers
# Identifiers: 3
#
# Searching for email: jane.doe@example.com
# Searching for phone: +1 (555) 234-5678
# Searching for name: Jane Doe
# (May find 0 results with demo scraper, or use real scrapers)
```

### Step 5: Check results

```bash
python3 cli.py summary 4

# Output: (if listings found)
# Listings: 2 found, 0 resolved
#   [found] Whitepages: https://www.whitepages.com/person/jane-doe
#   [found] FastPeopleSearch: https://www.fastpeoplesearch.com/jane-doe
```

---

## Scenario 2: Manage Takedown Requests

**Goal:** File and track takedown requests until resolved.

### Step 1: View action items

```bash
python3 cli.py report-actions

# Output:
# === ACTION ITEMS ===
#
# • David Green (ID: 1)
#   ⚠ 2 listings need review/filing
# • Jane Doe (ID: 4)
#   ⚠ 1 listings need review/filing
```

### Step 2: File takedown request

Manually visit the listing URL and file a request with the broker. Then mark it as filed:

```bash
# First, see listing details
python3 cli.py listings

# Find the listing ID (e.g., #3), then mark as filed:
# (Note: CLI doesn't have update-status yet, so use web UI or direct DB)
```

### Step 3: Use web UI to track

```bash
python3 web.py
# Open http://localhost:8080
# Click on person → see all listings
# Click "Mark Resolved" button for each completed takedown
```

### Step 4: Check progress

```bash
python3 cli.py report-person 1

# Output:
# Listings: 3 found, 1 resolved
#   [gone] Whitepages: https://...        ✓ Resolved
#   [pending_drop] BeenVerified: https:/. ⏳ Waiting
#   [found] FastPeopleSearch: https://... ✗ Not filed yet
```

---

## Scenario 3: Bulk Import & Export

**Goal:** Import a list of people from CSV and export results.

### Step 1: Create import file

```csv
name,country,region,timezone,email,phone,ssn,address
"John Smith",US,NY,"America/New_York",john@example.com,+12125551234,,
"Maria Garcia",US,TX,"America/Chicago",maria@example.com,+13125554567,,
"Bob Johnson",CA,ON,"America/Toronto",bob@example.com,+16475558901,,
```

Save as `people.csv`.

### Step 2: Import

```bash
python3 cli.py import-csv -f people.csv

# Output:
# ✓ Imported: John Smith
# ✓ Imported: Maria Garcia
# ✓ Imported: Bob Johnson
#
# Imported 3 people
```

### Step 3: Scan all

```bash
python3 cli.py batch-scan

# Scanning 6 people...
#
# Scanning David Green...
# [finds listings...]
#
# Scanning Alice Smith...
# [finds listings...]
# (etc.)
```

### Step 4: Export results

```bash
python3 cli.py export-csv

# Output:
# ✓ Exported to export_people.csv and export_listings.csv

# Now open in Excel/Sheets:
cat export_listings.csv
# Name,Country,Mode,Broker,URL,Status,PII,Found,Updated
# David Green,CA,dedicated,BeenVerified,https://www.beenverified.com/people/David-Green,filed,David+Green,2026-12-12T...,2026-12-12T...
# (etc.)
```

---

## Scenario 4: Generate Reports

**Goal:** Get executive summary of takedown progress.

### Overall stats

```bash
python3 cli.py stats

# Output:
# 📊 STATISTICS
#   Active People: 6
#   Total Brokers: 10
#   Listings Found: 12
#   Resolved: 2 (16%)
#   Pending Action: 10
```

### Broker coverage

```bash
python3 cli.py report-brokers

# Output:
# === DATA BROKER COVERAGE ===
#
# • Whitepages (NA)
#   Listings: 4
# • BeenVerified (NA)
#   Listings: 3
# • FastPeopleSearch (NA)
#   Listings: 2
# • Spokeo (NA)
#   Listings: 1
#
# Total Listings: 10
```

### Identifier exposure

```bash
python3 cli.py report-ids

# Output:
# === IDENTIFIER EXPOSURE ===
#
# EMAIL:
#   • Whitepages: 4 people
#   • BeenVerified: 3 people
#   • Spokeo: 2 people
# PHONE:
#   • FastPeopleSearch: 3 people
#   • Whitepages: 2 people
```

### Person report

```bash
python3 cli.py report-person 1

# Output:
# === TAKEDOWN REPORT: David Green ===
#
# Generated: 2026-12-12T16:30:00Z
# Person ID: 1
# Location: MB, CA
# Privacy Mode: dedicated
# Status: ACTIVE
#
# IDENTIFIERS (3)
#   • EMAIL: david.green@example.com
#   • EMAIL: test@example.com
#   • NAME: David Green
#
# LISTINGS (2 total)
#   Found: 1
#   Resolved: 0
#   Pending: 1
#
# LOCATIONS:
#   ⚠ [pending_drop] BeenVerified
#       https://www.beenverified.com/people/David-Green
#   ✗ [found] Whitepages
#       https://www.whitepages.com/person/David+Green
```

---

## Scenario 5: Web UI Workflow

**Goal:** Use GUI for easier management.

### Step 1: Start server

```bash
python3 web.py
# 🌐 Takedown tracker web UI running at http://localhost:8080
```

### Step 2: Dashboard

Visit `http://localhost:8080`

Shows:
- Overview stats (people, listings, resolved %)
- Quick links (add person, view pending, etc.)

### Step 3: Add person (GUI)

Click "Add Person" button:
- Form: name, country, region, timezone
- Submit → redirect to person details

### Step 4: Add identifier (GUI)

On person details page:
- Form: identifier kind (email/phone/ssn), value
- Submit → adds to person

### Step 5: Scan (GUI)

Click "🔍 Scan Brokers" button:
- Triggers `python3 cli.py scan [person_id]`
- Checks all data brokers
- Stores results in DB
- Redirects back to person details (now shows findings)

### Step 6: Mark resolved (GUI)

On person details:
- Each listing has status badge
- Click "Resolve" button for unresolved listings
- Updates status to "gone"
- Changes UI styling (green checkmark)

---

## Troubleshooting

### "Database not found"

```bash
python3 setup.py  # Reinitialize
```

### "Scraper returns 0 results"

Demo scraper only finds "test@example.com". To test with real brokers:
1. Install Playwright: `pip install playwright`
2. Download browsers: `playwright install`
3. Uncomment scrapers in `scraper_advanced.py`
4. Run `cli.py scan` again

### "No listings found after scan"

Check:
1. Person has identifiers: `python3 cli.py summary [id]`
2. Brokers in database: `python3 cli.py brokers`
3. Run test: `python3 cli.py add-id 1 email test@example.com` then `python3 cli.py scan 1`

### "Web UI won't start"

Check port 8080 is free:

```bash
lsof -i :8080  # See what's using it
python3 web.py --port 8081  # Use different port (if supported)
```

---

## Tips & Best Practices

1. **Regular exports**: Export data weekly to have backups
   ```bash
   python3 cli.py export-csv
   ```

2. **Batch operations**: Scan all monthly to catch new exposure
   ```bash
   python3 cli.py batch-scan
   ```

3. **Track compliance**: Use status field to audit takedown process
   - `found`: Just discovered
   - `filed`: Request sent
   - `pending_verify`: Waiting on broker
   - `gone`: Successfully removed

4. **Multiple regions**: Add people from different countries to track regional differences
   ```bash
   python3 cli.py add-person "Person Name" UK --region England
   python3 cli.py add-person "另一人" CN --region Beijing
   ```

5. **Privacy modes**: Use `anonymity_mode` to track different privacy strategies
   - `dedicated`: Full privacy track
   - `personal`: Partial  disclosures allowed
   - `max`: No privacy (baseline tracking)

---

## Next Steps

- **Expand brokers**: Add more scrapers in `scraper_advanced.py`
- **Automate**: Set up cron job for `batch-scan`
- **API**: Build REST API wrapper for integration
- **Notifications**: Add email alerts on status changes
- **Legal tracking**: Track response times from brokers

See `README.md` for full feature overview.
