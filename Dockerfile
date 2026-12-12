FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Copy application files
COPY *.py ./
COPY run.sh ./

# Make run script executable
RUN chmod +x /app/run.sh

# Expose ports
EXPOSE 8080 8081

CMD ["/app/run.sh"]
