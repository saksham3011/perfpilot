import os
import json
import time
import psycopg2
from kafka import KafkaConsumer

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka.perfpilot.svc.cluster.local:9092")
RECEIVER_TOPIC = os.getenv("RECEIVER_TOPIC", "receiver")
RECEIVER_GROUP_ID = os.getenv("RECEIVER_GROUP_ID", "receiver-consumer-group")

DB_HOST = os.getenv("DB_HOST", "postgres.perfpilot.svc.cluster.local")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "perfpilot")
DB_USER = os.getenv("DB_USER", "perfpilot")
DB_PASSWORD = os.getenv("DB_PASSWORD", "perfpilot123")


def init_db():
    """Create processed_telemetry collection in PostgreSQL DB."""
    while True:
        try:
            conn = psycopg2.connect(
                host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD
            )
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS processed_telemetry (
                    id SERIAL PRIMARY KEY,
                    telemetry_id VARCHAR(255) UNIQUE NOT NULL,
                    source_event_id VARCHAR(255) NOT NULL,
                    user_id VARCHAR(255) NOT NULL,
                    status VARCHAR(50) NOT NULL,
                    processed_metrics JSONB,
                    latency_avg DOUBLE PRECISION,
                    throughput DOUBLE PRECISION,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.commit()
            cur.close()
            conn.close()
            print("Successfully initialized processed_telemetry database table/collection!")
            break
        except Exception as e:
            print(f"Receiver Service waiting for Postgres DB connection... ({e})")
            time.sleep(3)


def start_receiver():
    print(f"Starting Third Service Receiver ({RECEIVER_GROUP_ID}) listening on Kafka pipe '{RECEIVER_TOPIC}'...")

    while True:
        try:
            consumer = KafkaConsumer(
                RECEIVER_TOPIC,
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS.split(","),
                group_id=RECEIVER_GROUP_ID,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                auto_offset_reset='earliest',
                enable_auto_commit=True
            )
            break
        except Exception as e:
            print(f"Receiver Service waiting for Kafka broker connection... ({e})")
            time.sleep(3)

    for msg in consumer:
        item = msg.value
        print(f"Receiver Service consumed message from Kafka pipe '{RECEIVER_TOPIC}': Partition={msg.partition}, Offset={msg.offset}")
        
        telemetry_id = item.get("telemetry_id")
        source_event_id = item.get("source_event_id")
        user_id = item.get("user_id", "usr_default")
        status = item.get("status", "processed")
        payload = item.get("payload", {})
        
        # Calculate processed metrics
        metrics = payload.get("metrics", payload)
        avg_latency = float(metrics.get("average_response_time", 0.0)) if isinstance(metrics, dict) else 0.0
        tput = float(metrics.get("throughput", 0.0)) if isinstance(metrics, dict) else 0.0

        try:
            conn = psycopg2.connect(
                host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD
            )
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO processed_telemetry (telemetry_id, source_event_id, user_id, status, processed_metrics, latency_avg, throughput)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (telemetry_id) DO NOTHING;
            """, (telemetry_id, source_event_id, user_id, status, json.dumps(metrics), avg_latency, tput))
            conn.commit()
            cur.close()
            conn.close()
            print(f"Receiver Service successfully wrote telemetry '{telemetry_id}' directly to DB collection 'processed_telemetry'!")

        except Exception as e:
            print(f"Receiver Service error persisting to PostgreSQL DB: {e}")


if __name__ == "__main__":
    init_db()
    start_receiver()
