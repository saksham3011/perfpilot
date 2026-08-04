import os
import json
import time
import uuid
import psycopg2
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import Optional

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://perfpilot:perfpilot123@postgres.perfpilot.svc.cluster.local:5432/perfpilot")
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka.perfpilot.svc.cluster.local:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "perfpilot-events")

app = FastAPI(
    title="PerfPilot Webhook API",
    description="AI Performance Engineering Platform Webhook Ingestion Service",
    version="1.0.0"
)

_producer = None


def get_kafka_producer():
    global _producer
    if _producer is None:
        try:
            from kafka import KafkaProducer
            _producer = KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS.split(","),
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                request_timeout_ms=3000
            )
            print(f"Connected Kafka Producer to {KAFKA_BOOTSTRAP_SERVERS}")
        except Exception as e:
            print(f"[Warning] Could not connect Kafka producer: {e}")
            _producer = False
    return _producer if _producer else None


def init_db():
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS webhook_events (
                id SERIAL PRIMARY KEY,
                event_id VARCHAR(255) UNIQUE NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                payload JSONB,
                received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        cur.close()
        conn.close()
        print("Webhook DB Table initialized successfully!")
    except Exception as e:
        print(f"[Warning] DB init error: {e}")


@app.on_event("startup")
def startup_event():
    init_db()


@app.get("/")
def root():
    return {"message": "PerfPilot Webhook Service 🚀"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/api/webhook/status")
def webhook_status():
    return {
        "status": "active",
        "service": "webhook-api",
        "kafka_topic": KAFKA_TOPIC,
        "database": "postgresql"
    }


@app.post("/api/v1/webhook")
@app.post("/api/v1/webhook/")
@app.post("/api/webhook")
@app.post("/api/webhook/")
async def receive_webhook(request: Request):
    try:
        payload = await request.json()
    except Exception:
        payload = {}
        
    event_id = f"evt_{int(time.time())}_{uuid.uuid4().hex[:8]}"
    user_id = payload.get("user_id", "usr_default")

    # Publish to Kafka
    producer = get_kafka_producer()
    published = False
    if producer:
        try:
            producer.send(KAFKA_TOPIC, value={
                "event_id": event_id,
                "user_id": user_id,
                "event_type": "webhook.received",
                "payload": payload
            })
            producer.flush()
            published = True
            print(f"Published event '{event_id}' to Kafka topic '{KAFKA_TOPIC}'")
        except Exception as e:
            print(f"Error producing to Kafka: {e}")

    # Persist to Postgres
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO webhook_events (event_id, user_id, payload)
            VALUES (%s, %s, %s)
            ON CONFLICT (event_id) DO NOTHING;
        """, (event_id, user_id, json.dumps(payload)))
        conn.commit()
        cur.close()
        conn.close()
        print(f"Saved event '{event_id}' to PostgreSQL DB!")
    except Exception as e:
        print(f"Error saving to DB: {e}")

    return {
        "status": "success",
        "event_id": event_id,
        "message": "Webhook payload received & forwarded to Kafka pipeline",
        "published_to_kafka": published
    }
