import os
import time
from datetime import datetime
from typing import Dict, Any, List

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

def get_kafka_topic_metrics(topic_name: str = "perfpilot-events", group_id: str = "varta-consumer-group") -> Dict[str, Any]:
    try:
        from kafka import KafkaConsumer, TopicPartition
        
        consumer = KafkaConsumer(
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS.split(","),
            group_id=group_id,
            enable_auto_commit=False,
            request_timeout_ms=3000
        )
        
        partitions = consumer.partitions_for_topic(topic_name)
        if not partitions:
            return {
                "topic": topic_name,
                "group_id": group_id,
                "status": "topic_not_found_or_empty",
                "total_published_messages": 0,
                "total_consumer_lag": 0,
                "partitions": []
            }
            
        topic_partitions = [TopicPartition(topic_name, p) for p in partitions]
        end_offsets = consumer.end_offsets(topic_partitions)
        
        partition_details = []
        total_lag = 0
        total_messages = 0
        
        for tp in topic_partitions:
            latest_offset = end_offsets.get(tp, 0)
            try:
                committed_offset = consumer.committed(tp) or 0
            except Exception:
                committed_offset = 0
                
            lag = max(0, latest_offset - committed_offset)
            total_lag += lag
            total_messages += latest_offset
            
            partition_details.append({
                "partition": tp.partition,
                "latest_offset": latest_offset,
                "committed_offset": committed_offset,
                "consumer_lag": lag
            })
            
        consumer.close()
        
        return {
            "topic": topic_name,
            "group_id": group_id,
            "status": "active",
            "total_published_messages": total_messages,
            "total_consumer_lag": total_lag,
            "partition_count": len(partitions),
            "partitions": partition_details
        }
    except Exception as e:
        return {
            "topic": topic_name,
            "group_id": group_id,
            "status": "offline_or_error",
            "error": str(e),
            "total_published_messages": 0,
            "total_consumer_lag": 0,
            "partitions": []
        }

def track_second_by_second_lag(duration_seconds: int = 10, topic_name: str = "perfpilot-events", group_id: str = "varta-consumer-group") -> List[Dict[str, Any]]:
    timeline = []
    start_time = time.time()
    
    for sec in range(1, duration_seconds + 1):
        metrics = get_kafka_topic_metrics(topic_name, group_id)
        point = {
            "second": sec,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "published_messages": metrics.get("total_published_messages", 0),
            "consumer_lag": metrics.get("total_consumer_lag", 0),
            "status": metrics.get("status", "unknown")
        }
        timeline.append(point)
        time.sleep(1)
        
    return timeline
