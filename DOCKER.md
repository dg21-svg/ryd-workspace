# Docker Deployment

Run Takedown Tracker in Docker containers for easy deployment and isolation.

## Quick Start

```bash
# Build and start all services
docker-compose up -d

# Web UI: http://localhost:8080 (login: admin/admin123)
# REST API: http://localhost:8081
# DB Browser: http://localhost:8888 (optional)
```

## Configuration

Set environment variables in `.env` or `docker-compose.yml`:

### Core Settings
- `TAKEDOWN_PASSWORD` - Login password (default: admin123)

### Notifications (Optional)
- `NOTIFICATIONS_SMTP_SERVER` - SMTP server (e.g., smtp.gmail.com)
- `NOTIFICATIONS_SMTP_PORT` - SMTP port (default: 587)
- `NOTIFICATIONS_SMTP_USER` - SMTP username
- `NOTIFICATIONS_SMTP_PASSWORD` - SMTP password
- `NOTIFICATIONS_ALERT_EMAIL` - Email to receive alerts

## Example: Gmail Notifications

```bash
export NOTIFICATIONS_SMTP_SERVER=smtp.gmail.com
export NOTIFICATIONS_SMTP_PORT=587
export NOTIFICATIONS_SMTP_USER=your-email@gmail.com
export NOTIFICATIONS_SMTP_PASSWORD=your-app-password
export NOTIFICATIONS_ALERT_EMAIL=your-email@gmail.com

docker-compose up -d
```

## Stop Services

```bash
docker-compose down
```

## View Logs

```bash
docker-compose logs -f takedown-tracker
```

## Database

SQLite database is stored in `./takedown.db` for persistence.

Optional: Use sqlite-web browser at http://localhost:8888 for database inspection.

## Email Notifications

Configure email alerts for new listings found during automated scans:

1. Copy `.env.example` to `.env`
2. Fill in SMTP credentials:
   - **Gmail**: Use app password (Settings > Security > App passwords)
   - **SendGrid**: Use API key as password
   - **AWS SES**: Use SMTP credentials from AWS console
   - **Other**: Any SMTP server with TLS support
3. Set `NOTIFICATIONS_ALERT_EMAIL` to receive alerts
4. Restart: `docker-compose up -d`

Notifications are sent when:
- New listings are found during scans
- Listings are marked as resolved
- Scan batches complete (optional)

## Production Deployment

For production:
1. Use a production SMTP service for notifications
2. Set strong `TAKEDOWN_PASSWORD`
3. Use environment file: `docker-compose --env-file .env.production up -d`
4. Add nginx/reverse proxy for TLS termination
5. Consider volume mounts for security on /db folder
6. Enable automated scans for continuous discovery
