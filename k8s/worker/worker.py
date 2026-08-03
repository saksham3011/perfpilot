import os
import json
import time
import uuid
import psycopg2
from kafka import KafkaConsumer, KafkaProducer

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka.perfpilot.svc.cluster.local:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "perfpilot-events")
KAFKA_GROUP_ID = os.getenv("KAFKA_GROUP_ID", "varta-consumer-group")
RECEIVER_TOPIC = os.getenv("RECEIVER_TOPIC", "receiver")

DB_HOST = os.getenv("DB_HOST", "postgres.perfpilot.svc.cluster.local")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "perfpilot")
DB_USER = os.getenv("DB_USER", "perfpilot")
DB_PASSWORD = os.getenv("DB_PASSWORD", "perfpilot123")


def init_db():
    while True:
        try:
            conn = psycopg2.connect(
                host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD
            )
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS processed_events (
                    id SERIAL PRIMARY KEY,
                    event_id VARCHAR(255) UNIQUE NOT NULL,
                    user_id VARCHAR(255) NOT NULL,
                    event_type VARCHAR(100) NOT NULL,
                    payload JSONB,
                    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.commit()
            cur.close()
            conn.close()
            print("Successfully initialized processed_events database table!")
            break
        except Exception as e:
            print(f"Waiting for Postgres DB connection... ({e})")
            time.sleep(3)


def get_producer():
    while True:
        try:
            producer = KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS.split(","),
                value_serializer=lambda v: json.dumps(v).encode("utf-8")
            )
            print(f"Varta Producer connected to Kafka pipe for topic '{RECEIVER_TOPIC}'")
            return producer
        except Exception as e:
            print(f"Waiting for Kafka Producer connection... ({e})")
            time.sleep(3)


def start_consumer():
    producer = get_producer()
    print(f"Starting Varta Worker Consumer ({KAFKA_GROUP_ID}) listening on '{KAFKA_TOPIC}'...")

    while True:
        try:
            consumer = KafkaConsumer(
                KAFKA_TOPIC,
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS.split(","),
                group_id=KAFKA_GROUP_ID,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                auto_offset_reset='earliest',
                enable_auto_commit=True
            )
            break
        except Exception as e:
            print(f"Waiting for Kafka Consumer connection... ({e})")
            time.sleep(3)

    for msg in consumer:
        event = msg.value
        print(f"Varta Received Message: Partition={msg.partition}, Offset={msg.offset}")
        try:
            conn = psycopg2.connect(
                host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD
            )
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO processed_events (event_id, user_id, event_type, payload)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (event_id) DO NOTHING;
            """, (event['event_id'], event.get('user_id', 'usr_default'), event.get('event_type', 'webhook'), json.dumps(event.get('payload', {}))))
            conn.commit()
            cur.close()
            conn.close()
            print(f"Varta saved event '{event['event_id']}' to Postgres DB!")

            # 2. Forward processed event payload onto new Kafka Pipe 'receiver'
            telemetry_payload = {
                "telemetry_id": f"tel_{int(time.time())}_{uuid.uuid4().hex[:6]}",
                "source_event_id": event['event_id'],
                "user_id": event.get('user_id', 'usr_default'),
                "status": "varta_processed",
                "payload": event.get('payload', {}),
                "timestamp": time.time()
            }
            producer.send(RECEIVER_TOPIC, value=telemetry_payload)
            producer.flush()
            print(f"Varta emitted payload to Kafka pipe '{RECEIVER_TOPIC}' for Third Receiver Service!")

        except Exception as e:
            print(f"Error in Varta processing pipeline: {e}")


if __name__ == "__main__":
    init_db()
    start_consumer()
