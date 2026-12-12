FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Copy application files
COPY *.py ./
COPY schema.sql ./

# Initialize database
RUN python3 -c "from db import init_db; init_db()" || true

# Expose ports
EXPOSE 8080 8081

# Run both servers
CMD python3 web.py & python3 api.py & wait
