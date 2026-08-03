FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*

# Copy requirements & install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application backend code
COPY backend/app /app/app

ENV PYTHONPATH=/app
ENV KAFKA_BOOTSTRAP_SERVERS="kafka.perfpilot.svc.cluster.local:9092"
ENV KAFKA_TOPIC="perfpilot-events"
ENV DATABASE_URL="postgresql://perfpilot:perfpilot123@postgres.perfpilot.svc.cluster.local:5432/perfpilot"

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
