# Railway Deployment

Deploy Takedown Tracker to Railway in 5 minutes.

## Prerequisites

1. GitHub account with this repo pushed
2. Railway account (free tier available at railway.app)
3. Git installed locally

## Deployment Steps

### 1. Push to GitHub

```bash
git remote add origin https://github.com/YOUR_USERNAME/ryd-workspace.git
git branch -M main
git push -u origin main
```

### 2. Create Railway Project

- Go to [railway.app](https://railway.app)
- Click "New Project"
- Select "Deploy from GitHub"
- Authorize GitHub
- Select this repository
- Click "Deploy"

### 3. Configure Environment Variables

In Railway dashboard, go to Variables tab and add:

```
TAKEDOWN_PASSWORD=YOUR_STRONG_PASSWORD
NOTIFICATIONS_SMTP_SERVER=smtp.gmail.com
NOTIFICATIONS_SMTP_PORT=587
NOTIFICATIONS_SMTP_USER=your-email@gmail.com
NOTIFICATIONS_SMTP_PASSWORD=your-app-password
NOTIFICATIONS_ALERT_EMAIL=your-email@gmail.com
```

**Note:** For Gmail, use an [App Password](https://support.google.com/accounts/answer/185833), not your regular password.

### 4. Add PostgreSQL (Optional)

For production, replace SQLite with PostgreSQL:

1. Click "Add Service" → PostgreSQL
2. Railway automatically adds `DATABASE_URL` env var
3. Update connection in code if needed

### 5. Configure Domain (Optional)

1. Click Settings → Domains
2. Add custom domain or use Railway's subdomain
3. Web UI will be accessible at your domain

## Post-Deployment

### Access Your Instance

- **Web UI**: `https://your-railway-domain.up.railway.app`
- **Login**: `admin` / (your TAKEDOWN_PASSWORD)
- **API**: `https://your-railway-domain.up.railway.app:8081/api/*`

### Monitor Logs

Railway dashboard shows real-time logs. Check for:
- Scanner startup: "🔄 Auto-scanner started"
- API responses: "GET /api/people"
- Errors: Any exceptions

### Database Persistence

- SQLite database persists in Railway's filesystem
- Backups recommended for production
- Consider PostgreSQL for multi-instance deployments

## Cost Estimate

Railway free tier includes:
- 500 hours/month compute
- 5GB bandwidth/month
- 100MB database storage

This app typically uses < 100 hours/month.

## Scaling

To increase capacity:

1. Go to Deployment settings
2. Increase Memory (default: 512MB, up to 2GB)
3. Enable auto-scaling if needed
4. Scale up for concurrent users

## Troubleshooting

### App won't start
Check logs for Python errors. Common issues:
- Missing environment variables
- Database corruption (delete and recreate)

### Scanner not running
Logs should show "🔄 Auto-scanner started". If not:
- Check deployment logs
- Verify no startup errors

### Emails not sending
Verify SMTP credentials:
```bash
# Test locally first
python3 -c "from notifications import send_email; send_email('Test', 'test')"
```

## Rollback

To rollback to previous version in Railway:
1. Go to Deployments tab
2. Click previous deployment
3. Click "Redeploy"

## Next Steps

- Monitor logs daily for first week
- Test email notifications
- Set strong password
- Enable automated backups if PostgreSQL
