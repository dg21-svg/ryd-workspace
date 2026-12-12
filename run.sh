#!/bin/sh
echo "Initializing database..."
python3 -c "from setup import init_db_silent; init_db_silent()"
echo "Starting services..."
# Kill any processes holding the ports (multiple approaches for compatibility)
for port in 8080 8081 8888; do
  kill -9 $(netstat -tlnp 2>/dev/null | grep ":$port " | awk '{print $NF}' | cut -d'/' -f1) 2>/dev/null || true
  kill -9 $(lsof -ti :$port) 2>/dev/null || true
done
sleep 1
echo "Starting all services..."
python3 web.py 2>&1 &
python3 api.py 2>&1 &
python3 scanner.py 2>&1 &
wait
