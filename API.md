# REST API Documentation

Minimal JSON REST API for integration with other systems.

## Quick Start

```bash
python3 api.py
# 🌐 Takedown Tracker API running at http://localhost:8081
```

## Endpoints

### GET /api/people
List all active people with pagination.

**Query Parameters:**
- `limit`: Items per page (default: 100, max: 1000)
- `offset`: Starting offset (default: 0)

**Example:**
```bash
curl "http://localhost:8081/api/people?limit=10&offset=0"
```

**Response:**
```json
{
  "total": 15,
  "limit": 10,
  "offset": 0,
  "people": [
    {
      "id": 1,
      "legal_name": "David Green",
      "residency_country": "CA",
      "residency_region": "MB",
      "timezone": "America/Chicago",
      "anonymity_mode": "dedicated",
      "active": 1
    }
  ]
}
```

### GET /api/people/:id
Get detailed person profile with identifiers and listings.

**Example:**
```bash
curl http://localhost:8081/api/people/1
```

**Response:**
```json
{
  "person": { ... },
  "identifiers": [
    {"id": 1, "kind": "email", "value": "david@example.com"},
    {"id": 2, "kind": "phone", "value": "+15551234567"}
  ],
  "listings_total": 3,
  "listings_resolved": 1,
  "listings": [
    {"id": 1, "url": "https://...", "status": "gone", "broker_name": "Whitepages"}
  ]
}
```

### POST /api/people
Create a new person.

**Request:**
```json
{
  "name": "Jane Doe",
  "country": "US",
  "region": "CA",
  "timezone": "America/Los_Angeles"
}
```

**Example:**
```bash
curl -X POST http://localhost:8081/api/people \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Jane Doe",
    "country": "US",
    "region": "CA",
    "timezone": "America/Los_Angeles"
  }'
```

**Response:**
```json
{
  "person_id": 5,
  "name": "Jane Doe",
  "country": "US"
}
```

### POST /api/people/:id/identifiers
Add an identifier (email, phone, etc.) to a person.

**Request:**
```json
{
  "kind": "email",
  "value": "jane@example.com"
}
```

**Example:**
```bash
curl -X POST http://localhost:8081/api/people/5/identifiers \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "email",
    "value": "jane@example.com"
  }'
```

**Response:**
```json
{
  "identifier_id": 15,
  "kind": "email",
  "value": "jane@example.com"
}
```

### GET /api/brokers
List all data brokers.

**Query Parameters:**
- `limit`: Items per page (default: 100)
- `offset`: Starting offset (default: 0)

**Example:**
```bash
curl "http://localhost:8081/api/brokers"
```

**Response:**
```json
{
  "total": 10,
  "limit": 100,
  "offset": 0,
  "brokers": [
    {
      "id": 1,
      "name": "Whitepages",
      "operator_region": "NA",
      "optout_url": "https://www.whitepages.com/opt_out"
    }
  ]
}
```

### GET /api/listings
List all listings (where personal data appears).

**Query Parameters:**
- `person_id`: Filter by person (optional)
- `limit`: Items per page (default: 100)
- `offset`: Starting offset (default: 0)

**Example:**
```bash
curl "http://localhost:8081/api/listings?person_id=1&limit=50"
```

**Response:**
```json
{
  "total": 5,
  "limit": 100,
  "offset": 0,
  "listings": [
    {
      "id": 1,
      "person_id": 1,
      "broker_id": 1,
      "url": "https://www.whitepages.com/person/David+Green",
      "status": "found",
      "pii_shown": "email",
      "created_at_utc": "2026-12-12T16:00:00Z"
    }
  ]
}
```

### POST /api/listings/:id/resolve
Mark a listing as resolved (removed from broker).

**Example:**
```bash
curl -X POST http://localhost:8081/api/listings/1/resolve
```

**Response:**
```json
{
  "listing_id": 1,
  "status": "gone"
}
```

### GET /api/stats
System-wide statistics.

**Example:**
```bash
curl http://localhost:8081/api/stats
```

**Response:**
```json
{
  "active_people": 5,
  "total_brokers": 10,
  "listings_found": 15,
  "listings_resolved": 3,
  "listings_pending": 8,
  "resolution_rate": 20.0
}
```

### GET /api/reports/actions
Pending action items (unresolved listings by person).

**Example:**
```bash
curl http://localhost:8081/api/reports/actions
```

**Response:**
```json
{
  "action_items": [
    {
      "person_id": 1,
      "name": "David Green",
      "pending": 2,
      "filed": 1
    }
  ]
}
```

### GET /api/reports/coverage
Broker coverage report (listings per broker).

**Example:**
```bash
curl http://localhost:8081/api/reports/coverage
```

**Response:**
```json
{
  "broker_coverage": [
    {
      "id": 1,
      "name": "Whitepages",
      "region": "NA",
      "listings": 5
    },
    {
      "id": 2,
      "name": "BeenVerified",
      "region": "NA",
      "listings": 3
    }
  ]
}
```

## Error Responses

All errors return JSON with status code and message:

```json
{
  "error": "Person not found"
}
```

**Status Codes:**
- `200`: OK
- `201`: Created
- `400`: Bad request (invalid parameters)
- `404`: Not found
- `500`: Server error

## CORS

API allows cross-origin requests (CORS enabled for all origins). Set header:
```
Access-Control-Allow-Origin: *
```

## Usage Examples

### Python
```python
import requests

# Get stats
stats = requests.get('http://localhost:8081/api/stats').json()
print(f"Found {stats['listings_found']} listings")

# Add person
person = requests.post('http://localhost:8081/api/people', json={
    'name': 'John Doe',
    'country': 'US',
    'region': 'CA'
}).json()
print(f"Created person #{person['person_id']}")

# Add identifier
requests.post(f"http://localhost:8081/api/people/{person['person_id']}/identifiers", json={
    'kind': 'email',
    'value': 'john@example.com'
})

# Get person details
details = requests.get(f"http://localhost:8081/api/people/{person['person_id']}").json()
print(f"Listings: {details['listings_total']}")
```

### JavaScript
```javascript
// Get stats
const stats = await fetch('http://localhost:8081/api/stats').then(r => r.json());
console.log(`Found ${stats.listings_found} listings`);

// Add person
const person = await fetch('http://localhost:8081/api/people', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    name: 'Jane Doe',
    country: 'US'
  })
}).then(r => r.json());

console.log(`Created person #${person.person_id}`);
```

### cURL
```bash
# Get all people
curl http://localhost:8081/api/people

# Add person
curl -X POST http://localhost:8081/api/people \
  -H "Content-Type: application/json" \
  -d '{"name":"Test","country":"US"}'

# Get person 1 details
curl http://localhost:8081/api/people/1

# Mark listing 1 as resolved
curl -X POST http://localhost:8081/api/listings/1/resolve
```

## Integration Examples

### Sync with external system
```bash
# Export all people via API
curl http://localhost:8081/api/people?limit=1000 | jq '.people' > people.json

# Sync to other system
for person in $(cat people.json | jq -r '.[] | @base64'); do
  _jq() {
    echo ${person} | base64 --decode | jq -r ${1}
  }
  ID=$(_jq '.id')
  NAME=$(_jq '.legal_name')
  
  # Send to external system
  curl -X POST https://external.system/people \
    -d "id=$ID&name=$NAME"
done
```

### Monitor for new listings
```bash
#!/bin/bash
while true; do
  stats=$(curl -s http://localhost:8081/api/stats)
  pending=$(echo $stats | jq '.listings_pending')
  
  if [ $pending -gt 0 ]; then
    echo "⚠️ $pending pending listings need action"
    
    # Send notification
    curl -X POST https://slack.webhook/... \
      -d "{\"text\":\"$pending listings pending\"}"
  fi
  
  sleep 300  # Check every 5 minutes
done
```

## Pagination

All list endpoints support pagination:

```bash
# Get first 50
curl "http://localhost:8081/api/people?limit=50&offset=0"

# Get next 50
curl "http://localhost:8081/api/people?limit=50&offset=50"

# Get all (use limit=1000 for max)
curl "http://localhost:8081/api/people?limit=1000"
```

## Rate Limiting

Currently no rate limiting. For production, add:
- Max requests/IP/minute
- Request throttling
- Token-based auth

## Security Notes

- **No authentication** currently (add for production)
- **CORS enabled** for all origins (restrict for production)
- **Input validation** on all endpoints
- **SQL injection prevention** via parameterized queries

For production deployment:
1. Add API key authentication
2. Restrict CORS origins
3. Add rate limiting
4. Enable HTTPS
5. Log all requests
6. Set resource limits

## Troubleshooting

### "Connection refused"
API not running. Start with:
```bash
python3 api.py
```

### "Cannot POST to /api/people"
Check JSON format is valid:
```bash
curl -X POST http://localhost:8081/api/people \
  -H "Content-Type: application/json" \
  -d '{"name":"Test","country":"US"}'
```

### CORS errors in browser
API has CORS enabled. If still failing:
1. Check API is running
2. Verify correct URL
3. Check browser console for details
