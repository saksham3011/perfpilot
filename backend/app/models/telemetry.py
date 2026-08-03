from sqlalchemy import Column, Integer, String, JSON, DateTime, Float
from datetime import datetime
from app.database.base import Base


class ProcessedTelemetry(Base):
    __tablename__ = "processed_telemetry"

    id = Column(Integer, primary_key=True, index=True)
    telemetry_id = Column(String(255), unique=True, nullable=False)
    source_event_id = Column(String(255), nullable=False)
    user_id = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False, default="processed")
    processed_metrics = Column(JSON, nullable=True)
    latency_avg = Column(Float, nullable=True)
    throughput = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
