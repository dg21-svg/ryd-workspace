#!/usr/bin/env python3
"""Minimal JSON REST API using stdlib http.server."""
import http.server
import json
import socket
import urllib.parse
from db import *
from reports import report_person_summary, report_action_items
from security import validate_add_person, validate_add_identifier

class ReuseAddrHTTPServer(http.server.HTTPServer):
    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        super().server_bind()

class APIHandler(http.server.BaseHTTPRequestHandler):

    def send_json(self, data, status=200):
        """Send JSON response."""
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode('utf-8'))

    def send_error_json(self, message, status=400):
        """Send JSON error response."""
        self.send_json({"error": message}, status)

    def do_GET(self):
        """Handle GET requests."""
        path = self.path.split('?')[0]
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)

        try:
            # GET /api/people
            if path == '/api/people':
                limit = int(query.get('limit', ['100'])[0])
                offset = int(query.get('offset', ['0'])[0])
                people = list_people(limit=limit, offset=offset)
                total = count_people()
                data = {
                    "total": total,
                    "limit": limit,
                    "offset": offset,
                    "people": [dict(p) for p in people]
                }
                self.send_json(data)

            # GET /api/people/:id
            elif path.startswith('/api/people/'):
                person_id = int(path.split('/')[-1])
                person = get_person(person_id)
                if not person:
                    self.send_error_json("Person not found", 404)
                    return
                summary = get_summary(person_id)
                data = {
                    "person": dict(person),
                    "identifiers": [dict(i) for i in summary['identifiers']],
                    "listings_total": summary['listings_total'],
                    "listings_resolved": summary['listings_resolved'],
                    "listings": [dict(l) for l in summary['listings']]
                }
                self.send_json(data)

            # GET /api/brokers
            elif path == '/api/brokers':
                limit = int(query.get('limit', ['100'])[0])
                offset = int(query.get('offset', ['0'])[0])
                brokers = list_brokers(limit=limit, offset=offset)
                total = count_brokers()
                data = {
                    "total": total,
                    "limit": limit,
                    "offset": offset,
                    "brokers": [dict(b) for b in brokers]
                }
                self.send_json(data)

            # GET /api/listings
            elif path == '/api/listings':
                limit = int(query.get('limit', ['100'])[0])
                offset = int(query.get('offset', ['0'])[0])
                person_id = query.get('person_id', [None])[0]
                if person_id:
                    person_id = int(person_id)
                listings = list_listings(person_id=person_id, limit=limit, offset=offset)
                total = count_listings(person_id=person_id)
                data = {
                    "total": total,
                    "limit": limit,
                    "offset": offset,
                    "listings": [dict(l) for l in listings]
                }
                self.send_json(data)

            # GET /api/stats
            elif path == '/api/stats':
                with get_db() as conn:
                    people = conn.execute("SELECT COUNT(*) as cnt FROM person WHERE active = 1").fetchone()['cnt']
                    listings = conn.execute("SELECT COUNT(*) as cnt FROM listing").fetchone()['cnt']
                    resolved = conn.execute("SELECT COUNT(*) as cnt FROM listing WHERE status = 'gone'").fetchone()['cnt']
                    pending = conn.execute("SELECT COUNT(*) as cnt FROM listing WHERE status IN ('found', 'pending_verify')").fetchone()['cnt']
                    brokers = conn.execute("SELECT COUNT(*) as cnt FROM broker").fetchone()['cnt']

                data = {
                    "active_people": people,
                    "total_brokers": brokers,
                    "listings_found": listings,
                    "listings_resolved": resolved,
                    "listings_pending": pending,
                    "resolution_rate": round(100 * resolved / listings, 1) if listings else 0
                }
                self.send_json(data)

            # GET /api/reports/actions
            elif path == '/api/reports/actions':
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

                items = [{"person_id": d['id'], "name": d['legal_name'], "pending": d['pending'], "filed": d['filed']} for d in data]
                self.send_json({"action_items": items})

            # GET /api/reports/coverage
            elif path == '/api/reports/coverage':
                with get_db() as conn:
                    brokers = conn.execute("""
                        SELECT b.id, b.name, b.operator_region, COUNT(l.id) as listing_count
                        FROM broker b
                        LEFT JOIN listing l ON b.id = l.broker_id
                        GROUP BY b.id
                        ORDER BY listing_count DESC
                    """).fetchall()

                data = [{"id": b['id'], "name": b['name'], "region": b['operator_region'], "listings": b['listing_count']} for b in brokers]
                self.send_json({"broker_coverage": data})

            else:
                self.send_error_json("Not found", 404)

        except ValueError as e:
            self.send_error_json(f"Invalid parameter: {e}", 400)
        except Exception as e:
            self.send_error_json(f"Server error: {e}", 500)

    def do_POST(self):
        """Handle POST requests."""
        path = self.path
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')

        try:
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            self.send_error_json("Invalid JSON", 400)
            return

        try:
            # POST /api/people
            if path == '/api/people':
                name = data.get('name')
                country = data.get('country')
                region = data.get('region')
                timezone = data.get('timezone', 'UTC')

                if not name or not country:
                    self.send_error_json("Missing required fields: name, country", 400)
                    return

                name, country, region, timezone = validate_add_person(name, country, region, timezone)
                person_id = add_person(name, country, region, timezone)

                self.send_json({"person_id": person_id, "name": name, "country": country}, 201)

            # POST /api/people/:id/identifiers
            elif path.startswith('/api/people/') and '/identifiers' in path:
                person_id = int(path.split('/')[3])
                kind = data.get('kind')
                value = data.get('value')

                if not kind or not value:
                    self.send_error_json("Missing required fields: kind, value", 400)
                    return

                person_id, kind, value = validate_add_identifier(person_id, kind, value)
                identifier_id = add_identifier(person_id, kind, value)

                self.send_json({"identifier_id": identifier_id, "kind": kind, "value": value}, 201)

            # POST /api/listings/:id/resolve
            elif '/resolve' in path:
                listing_id = int(path.split('/')[3])
                update_listing_status(listing_id, 'gone')
                self.send_json({"listing_id": listing_id, "status": "gone"})

            else:
                self.send_error_json("Not found", 404)

        except ValueError as e:
            self.send_error_json(f"Invalid parameter: {e}", 400)
        except Exception as e:
            self.send_error_json(f"Server error: {e}", 500)

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        """Suppress logging."""
        pass

def run_api(port=8081):
    """Run API server."""
    server = ReuseAddrHTTPServer(('0.0.0.0', port), APIHandler)
    print(f"🌐 Takedown Tracker API running at http://localhost:{port}")
    print(f"   Documentation:")
    print(f"     GET  /api/people                    - List people")
    print(f"     GET  /api/people/:id                - Get person details")
    print(f"     POST /api/people                    - Add person")
    print(f"     POST /api/people/:id/identifiers    - Add identifier")
    print(f"     GET  /api/brokers                   - List brokers")
    print(f"     GET  /api/listings                  - List listings")
    print(f"     POST /api/listings/:id/resolve      - Mark resolved")
    print(f"     GET  /api/stats                     - System statistics")
    print(f"     GET  /api/reports/actions           - Pending actions")
    print(f"     GET  /api/reports/coverage          - Broker coverage\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()

if __name__ == '__main__':
    run_api()
