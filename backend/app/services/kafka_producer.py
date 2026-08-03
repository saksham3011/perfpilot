import os
import json
import logging
from typing import Dict, Any

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "perfpilot-events")

_producer = None


def get_kafka_producer():
    global _producer
    if _producer is None:
        try:
            from kafka import KafkaProducer
            _producer = KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS.split(","),
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                request_timeout_ms=3000,
                max_block_ms=3000
            )
            logging.info(f"[Kafka Producer] Connected to {KAFKA_BOOTSTRAP_SERVERS}")
        except Exception as e:
            logging.warning(f"[Kafka Producer Warning] Could not connect to Kafka ({e}). Running in fallback mode.")
            _producer = False
    return _producer if _producer else None


def publish_webhook_event(event_type: str, event_id: str, user_id: str, payload: Dict[str, Any]) -> bool:
    """Publish webhook event to Kafka topic for Worker consumer processing."""
    producer = get_kafka_producer()
    
    event_data = {
        "event_id": event_id,
        "user_id": user_id,
        "event_type": event_type,
        "payload": payload
    }

    if producer:
        try:
            future = producer.send(KAFKA_TOPIC, value=event_data)
            producer.flush(timeout=2)
            logging.info(f"[Kafka Producer] Published event '{event_id}' to topic '{KAFKA_TOPIC}'")
            return True
        except Exception as e:
            logging.error(f"[Kafka Producer Error] Failed to publish event: {e}")
            return False
    else:
        logging.info(f"[Kafka Producer Fallback] Kafka broker unavailable. Logged event '{event_id}' locally.")
        return False
