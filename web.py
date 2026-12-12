#!/usr/bin/env python3
import http.server
import socket
import urllib.parse
from db import *
from reports import report_person_summary, report_action_items
from scraper import search_person
from auth import verify_session, create_session, verify_login, invalidate_session
from notifications import notify_listing_resolved, notify_listing_found, notify_scan_complete

class ReuseAddrHTTPServer(http.server.HTTPServer):
    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        super().server_bind()

class TakedownHandler(http.server.BaseHTTPRequestHandler):

    def get_session_token(self):
        """Extract session token from cookies."""
        cookies = self.headers.get('Cookie', '')
        for cookie in cookies.split(';'):
            parts = cookie.strip().split('=')
            if parts[0] == 'session' and len(parts) == 2:
                return parts[1]
        return None

    def check_auth(self):
        """Check if user is authenticated. Redirect to login if not."""
        token = self.get_session_token()
        username = verify_session(token)
        if not username:
            self.send_response(302)
            self.send_header('Location', '/login')
            self.end_headers()
            return False
        return True

    def set_session_cookie(self, token):
        """Set session cookie in response."""
        self.send_header('Set-Cookie', f'session={token}; Path=/; Max-Age=86400; HttpOnly')

    def html_header(self, title="Takedown Tracker", authenticated=False):
        nav_logout = '<a href="/logout" style="float: right;">Logout</a>' if authenticated else ''
        return f"""<!DOCTYPE html>
<html>
<head>
    <title>{title}</title>
    <style>
        body {{ font-family: system-ui; max-width: 1200px; margin: 0 auto; padding: 20px; background: #f5f5f5; }}
        h1 {{ color: #333; border-bottom: 2px solid #0066cc; padding-bottom: 10px; }}
        a {{ color: #0066cc; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        nav {{ background: white; padding: 10px; border-radius: 5px; margin-bottom: 20px; }}
        nav a {{ margin-right: 15px; }}
        .card {{ background: white; padding: 15px; border-radius: 5px; margin-bottom: 15px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        input, select, textarea {{ padding: 8px; margin: 5px 0; border: 1px solid #ddd; border-radius: 3px; width: 100%; max-width: 400px; box-sizing: border-box; }}
        button {{ background: #0066cc; color: white; padding: 10px 20px; border: none; border-radius: 3px; cursor: pointer; margin-top: 10px; }}
        button:hover {{ background: #0052a3; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #f0f0f0; font-weight: bold; }}
        .status-found {{ color: #cc0000; }}
        .status-resolved {{ color: #00cc00; }}
        .status-pending {{ color: #ff9900; }}
        .alert {{ background: #fff3cd; border: 1px solid #ffc107; padding: 10px; border-radius: 3px; margin: 10px 0; }}
    </style>
</head>
<body>
    <h1>📋 Takedown Tracker</h1>
    <nav>
        <a href="/">Dashboard</a>
        <a href="/people">People</a>
        <a href="/brokers">Brokers</a>
        <a href="/listings">Listings</a>
        <a href="/actions">Actions</a>
        {nav_logout}
    </nav>
"""

    def html_footer(self):
        return "</body></html>"

    def render(self, content):
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))

    def do_GET(self):
        path = self.path.split('?')[0]

        # Login and logout don't need auth
        if path == '/login':
            self.login_form()
            return
        elif path == '/logout':
            self.logout()
            return

        # All other routes require authentication
        if not self.check_auth():
            return

        if path == '/':
            self.dashboard()
        elif path == '/people':
            self.list_people()
        elif path == '/people/add':
            self.add_person_form()
        elif path == '/brokers':
            self.list_brokers()
        elif path == '/listings':
            self.list_listings()
        elif path == '/actions':
            self.action_items()
        elif path.startswith('/person/'):
            person_id = int(path.split('/')[-1])
            self.view_person(person_id)
        elif path.startswith('/scan/'):
            person_id = int(path.split('/')[-1])
            self.scan_person_page(person_id)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        params = urllib.parse.parse_qs(body)

        # Login doesn't need auth
        if self.path == '/login':
            self.handle_login(params)
            return

        # All other routes require authentication
        if not self.check_auth():
            return

        if self.path == '/people/add':
            self.handle_add_person(params)
        elif self.path.startswith('/person/') and '/identifier/add' in self.path:
            person_id = int(self.path.split('/')[2])
            self.handle_add_identifier(person_id, params)
        elif self.path.startswith('/listing/resolve/'):
            listing_id = int(self.path.split('/')[-1])
            self.handle_resolve_listing(listing_id, params)
        elif self.path == '/listings/bulk':
            self.handle_bulk_listings(params)
        elif self.path.startswith('/scan/'):
            person_id = int(self.path.split('/')[-1])
            self.handle_scan(person_id, params)
        else:
            self.send_response(404)
            self.end_headers()

    def dashboard(self):
        with get_db() as conn:
            people_count = conn.execute("SELECT COUNT(*) as cnt FROM person WHERE active = 1").fetchone()['cnt']
            listings_count = conn.execute("SELECT COUNT(*) as cnt FROM listing").fetchone()['cnt']
            resolved_count = conn.execute("SELECT COUNT(*) as cnt FROM listing WHERE status = 'gone'").fetchone()['cnt']

        content = self.html_header("Dashboard", authenticated=True)
        content += f"""
    <div class="card">
        <h2>Overview</h2>
        <table>
            <tr>
                <td><strong>Active People:</strong></td>
                <td>{people_count}</td>
            </tr>
            <tr>
                <td><strong>Total Listings Found:</strong></td>
                <td>{listings_count}</td>
            </tr>
            <tr>
                <td><strong>Resolved:</strong></td>
                <td>{resolved_count}</td>
            </tr>
        </table>
    </div>

    <div class="card">
        <h2>Quick Actions</h2>
        <ul>
            <li><a href="/people">View all people</a></li>
            <li><a href="/people/add">Add new person</a></li>
            <li><a href="/actions">View pending actions</a></li>
        </ul>
    </div>
"""
        content += self.html_footer()
        self.render(content)

    def list_people(self):
        query_string = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query_string)
        search = params.get('search', [''])[0]
        country_filter = params.get('country', [''])[0]

        people = list_people(active_only=True)
        if search:
            people = [p for p in people if search.lower() in p['legal_name'].lower()]
        if country_filter:
            people = [p for p in people if p['residency_country'] == country_filter]

        content = self.html_header("People", authenticated=True)
        content += "<div class='card'><h2>People</h2>"
        content += f"<a href='/people/add'><button>+ Add Person</button></a>"

        # Search and filter form
        content += f"""
        <form method="GET" action="/people" style="margin-top: 15px; margin-bottom: 15px;">
            <input type="text" name="search" placeholder="Search by name..." value="{search}" style="max-width: 300px;">
            <input type="text" name="country" placeholder="Filter by country..." value="{country_filter}" style="max-width: 150px;">
            <button type="submit">Filter</button>
            {f'<a href="/people"><button type="button">Clear</button></a>' if search or country_filter else ''}
        </form>
        """

        content += "<table><tr><th>Name</th><th>Country</th><th>Mode</th><th>Listings</th><th>Actions</th></tr>"

        for p in people:
            with get_db() as conn:
                count = conn.execute("SELECT COUNT(*) as cnt FROM listing WHERE person_id = ?", (p['id'],)).fetchone()['cnt']
            content += f"<tr><td><a href='/person/{p['id']}'>{p['legal_name']}</a></td><td>{p['residency_country']}</td><td>{p['anonymity_mode']}</td><td>{count}</td>"
            content += f"<td><a href='/person/{p['id']}'>View</a> | <a href='/scan/{p['id']}'>Scan</a></td></tr>"

        content += "</table></div>"
        content += self.html_footer()
        self.render(content)

    def add_person_form(self):
        content = self.html_header("Add Person", authenticated=True)
        content += """
    <div class="card">
        <h2>Add New Person</h2>
        <form method="POST" action="/people/add">
            <div>
                <label>Legal Name:</label>
                <input type="text" name="name" required>
            </div>
            <div>
                <label>Country (ISO 2):</label>
                <input type="text" name="country" required maxlength="2">
            </div>
            <div>
                <label>Region/State:</label>
                <input type="text" name="region">
            </div>
            <div>
                <label>Timezone:</label>
                <input type="text" name="timezone" value="UTC">
            </div>
            <button type="submit">Add Person</button>
        </form>
    </div>
"""
        content += self.html_footer()
        self.render(content)

    def view_person(self, person_id):
        person = get_person(person_id)
        if not person:
            self.send_response(404)
            self.end_headers()
            return

        summary = get_summary(person_id)

        content = self.html_header(person['legal_name'], authenticated=True)
        content += f"""
    <div class="card">
        <h2>{person['legal_name']}</h2>
        <p><strong>Country:</strong> {person['residency_country']}</p>
        <p><strong>Mode:</strong> {person['anonymity_mode']}</p>
        <p><strong>Timezone:</strong> {person['timezone']}</p>

        <h3>Identifiers ({len(summary['identifiers'])})</h3>
        <table>
            <tr><th>Type</th><th>Value</th></tr>
"""
        for ident in summary['identifiers']:
            content += f"<tr><td>{ident['kind']}</td><td>{ident['value']}</td></tr>"

        content += """
        </table>
        <form method="POST" action="/person/{}/identifier/add" style="margin-top: 10px;">
            <input type="text" name="kind" placeholder="Kind (email/phone/ssn)" required>
            <input type="text" name="value" placeholder="Value" required>
            <button type="submit">Add Identifier</button>
        </form>

        <h3>Listings ({} found, {} resolved)</h3>
""".format(person_id, summary['listings_total'], summary['listings_resolved'])

        if summary['listings']:
            content += "<table><tr><th>Broker</th><th>URL</th><th>Status</th><th>Action</th></tr>"
            for listing in summary['listings']:
                content += f"<tr><td>{listing['broker_name']}</td><td><a href='{listing['url']}'>{listing['url'][:50]}...</a></td><td>{listing['status']}</td>"
                if listing['status'] != 'gone':
                    content += f"<td><a href='/listing/resolve/{listing['id']}'>Resolve</a></td>"
                content += "</tr>"
            content += "</table>"

        content += f"""
        <a href="/scan/{person_id}"><button style="margin-top: 10px;">🔍 Scan Brokers</button></a>
    </div>
"""
        content += self.html_footer()
        self.render(content)

    def scan_person_page(self, person_id):
        person = get_person(person_id)
        if not person:
            self.send_response(404)
            self.end_headers()
            return

        content = self.html_header(f"Scan {person['legal_name']}", authenticated=True)
        content += f"""
    <div class="card">
        <h2>Scan {person['legal_name']}</h2>
        <form method="POST" action="/scan/{person_id}">
            <p>This will search for this person's identifiers across all data brokers.</p>
            <button type="submit">Start Scan</button>
        </form>
        <p><a href="/person/{person_id}">← Back to person</a></p>
    </div>
"""
        content += self.html_footer()
        self.render(content)

    def list_brokers(self):
        query_string = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query_string)
        search = params.get('search', [''])[0]
        region_filter = params.get('region', [''])[0]

        brokers = list_brokers()
        if search:
            brokers = [b for b in brokers if search.lower() in b['name'].lower()]
        if region_filter:
            brokers = [b for b in brokers if b['operator_region'] == region_filter]

        content = self.html_header("Data Brokers", authenticated=True)
        content += "<div class='card'><h2>Data Brokers</h2>"

        # Search and filter form
        content += f"""
        <form method="GET" action="/brokers" style="margin-bottom: 15px;">
            <input type="text" name="search" placeholder="Search by name..." value="{search}" style="max-width: 300px;">
            <input type="text" name="region" placeholder="Filter by region..." value="{region_filter}" style="max-width: 150px;">
            <button type="submit">Filter</button>
            {f'<a href="/brokers"><button type="button">Clear</button></a>' if search or region_filter else ''}
        </form>
        """

        content += "<table><tr><th>Name</th><th>Region</th><th>Optout URL</th></tr>"

        for b in brokers:
            content += f"<tr><td>{b['name']}</td><td>{b['operator_region']}</td>"
            if b['optout_url']:
                content += f"<td><a href='{b['optout_url']}'>Link</a></td>"
            else:
                content += "<td>-</td>"
            content += "</tr>"

        content += "</table></div>"
        content += self.html_footer()
        self.render(content)

    def list_listings(self):
        query_string = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query_string)
        status_filter = params.get('status', [''])[0]
        search = params.get('search', [''])[0]

        listings = list_listings()
        if status_filter and status_filter != 'all':
            listings = [l for l in listings if l['status'] == status_filter]
        if search:
            listings = [l for l in listings if search.lower() in l['legal_name'].lower() or search.lower() in l['broker_name'].lower()]

        content = self.html_header("Listings", authenticated=True)
        content += "<div class='card'><h2>All Listings</h2>"

        # Search and filter form
        content += f"""
        <form method="GET" action="/listings" style="margin-bottom: 15px;">
            <input type="text" name="search" placeholder="Search by person/broker..." value="{search}" style="max-width: 300px;">
            <select name="status" style="max-width: 150px;">
                <option value="">All Statuses</option>
                <option value="found" {'selected' if status_filter == 'found' else ''}>Found</option>
                <option value="pending" {'selected' if status_filter == 'pending' else ''}>Pending</option>
                <option value="gone" {'selected' if status_filter == 'gone' else ''}>Resolved</option>
            </select>
            <button type="submit">Filter</button>
            {f'<a href="/listings"><button type="button">Clear</button></a>' if search or status_filter else ''}
        </form>
        """

        if listings:
            # Bulk actions form
            content += """
            <form method="POST" action="/listings/bulk" id="bulk_form" style="margin-bottom: 15px;">
                <label>
                    <input type="checkbox" id="select_all" onclick="document.querySelectorAll('input[name=listing_ids]').forEach(c => c.checked = this.checked)">
                    Select All
                </label>
                <button type="submit" name="action" value="mark_resolved" style="margin-left: 20px;">Mark Selected as Resolved</button>
            </form>
            """

            content += "<table><tr><th><input type='checkbox' id='select_all_header'></th><th>Person</th><th>Broker</th><th>Status</th><th>URL</th><th>Action</th></tr>"

            for l in listings:
                content += f"<tr><td><input type='checkbox' name='listing_ids' value='{l['id']}' form='bulk_form'></td>"
                content += f"<td><a href='/person/{l['person_id']}'>{l['legal_name']}</a></td><td>{l['broker_name']}</td>"
                status_class = f"status-{l['status']}"
                content += f"<td class='{status_class}'>{l['status']}</td>"
                content += f"<td><a href='{l['url']}' target='_blank'>{l['url'][:40]}...</a></td>"
                if l['status'] != 'gone':
                    content += f"<td><a href='/listing/resolve/{l['id']}'>Mark Resolved</a></td>"
                else:
                    content += "<td>✓ Resolved</td>"
                content += "</tr>"

            content += "</table>"
        else:
            content += "<p>No listings found.</p>"

        content += "</div>"
        content += self.html_footer()
        self.render(content)

    def action_items(self):
        content = self.html_header("Action Items", authenticated=True)
        content += "<div class='card'>"
        content += "<h2>Pending Actions</h2>"
        content += "<pre>" + report_action_items() + "</pre>"
        content += "</div>"
        content += self.html_footer()
        self.render(content)

    def handle_add_person(self, params):
        name = params.get('name', [''])[0]
        country = params.get('country', [''])[0]
        region = params.get('region', [''])[0]
        timezone = params.get('timezone', ['UTC'])[0]

        if name and country:
            person_id = add_person(name, country, region or None, timezone)
            self.send_response(302)
            self.send_header('Location', f'/person/{person_id}')
            self.end_headers()
        else:
            self.send_response(400)
            self.end_headers()

    def handle_add_identifier(self, person_id, params):
        kind = params.get('kind', [''])[0]
        value = params.get('value', [''])[0]

        if kind and value:
            add_identifier(person_id, kind, value)
            self.send_response(302)
            self.send_header('Location', f'/person/{person_id}')
            self.end_headers()
        else:
            self.send_response(400)
            self.end_headers()

    def handle_resolve_listing(self, listing_id, params):
        with get_db() as conn:
            listing = conn.execute("SELECT * FROM listing WHERE id = ?", (listing_id,)).fetchone()
            person = conn.execute("SELECT legal_name FROM person WHERE id = ?", (listing['person_id'],)).fetchone()
            broker = conn.execute("SELECT name FROM broker WHERE id = ?", (listing['broker_id'],)).fetchone()

        update_listing_status(listing_id, 'gone')
        notify_listing_resolved(person['legal_name'], broker['name'], listing['url'])

        self.send_response(302)
        self.send_header('Location', '/')
        self.end_headers()

    def handle_scan(self, person_id, params):
        search_person(person_id)
        self.send_response(302)
        self.send_header('Location', f'/person/{person_id}')
        self.end_headers()

    def handle_bulk_listings(self, params):
        listing_ids = params.get('listing_ids', [])
        action = params.get('action', [''])[0]

        if action == 'mark_resolved':
            for listing_id in listing_ids:
                try:
                    lid = int(listing_id)
                    with get_db() as conn:
                        listing = conn.execute("SELECT * FROM listing WHERE id = ?", (lid,)).fetchone()
                        person = conn.execute("SELECT legal_name FROM person WHERE id = ?", (listing['person_id'],)).fetchone()
                        broker = conn.execute("SELECT name FROM broker WHERE id = ?", (listing['broker_id'],)).fetchone()

                    update_listing_status(lid, 'gone')
                    notify_listing_resolved(person['legal_name'], broker['name'], listing['url'])
                except (ValueError, TypeError):
                    pass

        self.send_response(302)
        self.send_header('Location', '/listings')
        self.end_headers()

    def login_form(self):
        content = """<!DOCTYPE html>
<html>
<head>
    <title>Login - Takedown Tracker</title>
    <style>
        body { font-family: system-ui; display: flex; justify-content: center; align-items: center; height: 100vh; background: #f5f5f5; margin: 0; }
        .login-box { background: white; padding: 40px; border-radius: 5px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); width: 300px; }
        h1 { text-align: center; color: #333; }
        input { width: 100%; padding: 10px; margin: 10px 0; border: 1px solid #ddd; border-radius: 3px; box-sizing: border-box; }
        button { width: 100%; padding: 10px; background: #0066cc; color: white; border: none; border-radius: 3px; cursor: pointer; font-size: 16px; }
        button:hover { background: #0052a3; }
        .error { color: #cc0000; text-align: center; margin-bottom: 10px; }
    </style>
</head>
<body>
    <div class="login-box">
        <h1>🔒 Takedown Tracker</h1>
        <form method="POST" action="/login">
            <input type="text" name="username" placeholder="Username" required autofocus>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit">Login</button>
        </form>
        <p style="text-align: center; color: #666; font-size: 12px; margin-top: 20px;">Default: admin / admin123</p>
    </div>
</body>
</html>"""
        self.render(content)

    def handle_login(self, params):
        username = params.get('username', [''])[0]
        password = params.get('password', [''])[0]

        if verify_login(username, password):
            try:
                token = create_session(username)
                self.send_response(302)
                self.send_header('Location', '/')
                self.set_session_cookie(token)
                self.end_headers()
            except Exception as e:
                print(f"ERROR in create_session: {type(e).__name__}: {e}", flush=True)
                import traceback
                traceback.print_exc()
                self.send_response(500)
                self.send_header('Content-type', 'text/plain')
                self.end_headers()
                self.wfile.write(f"Server error: {e}".encode())
        else:
            content = """<!DOCTYPE html>
<html>
<head>
    <title>Login - Takedown Tracker</title>
    <style>
        body { font-family: system-ui; display: flex; justify-content: center; align-items: center; height: 100vh; background: #f5f5f5; margin: 0; }
        .login-box { background: white; padding: 40px; border-radius: 5px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); width: 300px; }
        h1 { text-align: center; color: #333; }
        input { width: 100%; padding: 10px; margin: 10px 0; border: 1px solid #ddd; border-radius: 3px; box-sizing: border-box; }
        button { width: 100%; padding: 10px; background: #0066cc; color: white; border: none; border-radius: 3px; cursor: pointer; font-size: 16px; }
        button:hover { background: #0052a3; }
        .error { color: #cc0000; text-align: center; margin-bottom: 10px; padding: 10px; background: #ffe6e6; border-radius: 3px; }
    </style>
</head>
<body>
    <div class="login-box">
        <h1>🔒 Takedown Tracker</h1>
        <div class="error">Invalid username or password</div>
        <form method="POST" action="/login">
            <input type="text" name="username" placeholder="Username" required autofocus>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit">Login</button>
        </form>
    </div>
</body>
</html>"""
            self.render(content)

    def logout(self):
        token = self.get_session_token()
        if token:
            invalidate_session(token)
        self.send_response(302)
        self.send_header('Location', '/login')
        self.end_headers()

    def log_message(self, format, *args):
        pass  # silence logging

def run_server(port=8080):
    server = ReuseAddrHTTPServer(('0.0.0.0', port), TakedownHandler)
    print(f"🌐 Takedown tracker web UI running at http://localhost:{port}")
    print(f"   Dashboard: http://localhost:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()

if __name__ == '__main__':
    run_server()
