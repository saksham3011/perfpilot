from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
from datetime import datetime

class WebhookEventPayload(BaseModel):
    event_id: Optional[str] = Field(None, description="Unique identifier for the event")
    user_id: str = Field(..., description="ID of the user initiating the event")
    event_type: str = Field("ORDER_CREATED", description="Type of event (e.g. ORDER_CREATED, PAYMENT_PROCESSED)")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Event payload data")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

class WebhookResponse(BaseModel):
    status: str
    message: str
    event_id: str
    topic: str
