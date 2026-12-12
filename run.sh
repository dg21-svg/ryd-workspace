#!/bin/sh
echo "Initializing database..."
python3 -c "from setup import init_db_silent; init_db_silent()"
echo "Starting services..."
fuser -k 8080/tcp 2>/dev/null
fuser -k 8081/tcp 2>/dev/null
fuser -k 8888/tcp 2>/dev/null
echo "Starting web and scanner in background..."
python3 web.py 2>&1 &
python3 scanner.py 2>&1 &
echo "Starting API server in foreground..."
python3 api.py
