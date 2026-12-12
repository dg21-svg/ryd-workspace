FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Copy application files
COPY *.py ./

# Initialize database
RUN python3 -c "from db import init_db; init_db()" || true

# Expose ports
EXPOSE 8080 8081

# Run servers and scanner
RUN echo '#!/bin/sh' > /app/run.sh && \
    echo 'python3 web.py & python3 api.py & python3 scanner.py; wait' >> /app/run.sh && \
    chmod +x /app/run.sh
CMD ["/app/run.sh"]
