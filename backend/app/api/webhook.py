import os
import sys
import uuid
import time
from fastapi import APIRouter, HTTPException, BackgroundTasks, Request
from pydantic import BaseModel
from typing import Optional, Dict, Any

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config.settings import OUTPUT_FOLDER, TESTPLAN_FOLDER, JMETER_BIN
from utils.file_utils import check_file_exists
from utils.jmx_utils import find_jmx_files
from utils.execution_utils import create_execution_folder
from jmeter.runner import run_test_plan
from reporting.jtl_analyzer import analyze_jtl
from reporting.summary_writer import save_summary
from app.services.webhook_service import send_webhook_notification
from app.services.kafka_producer import publish_webhook_event

router = APIRouter(tags=["Webhooks & Kafka Pipeline"])


class WebhookTriggerRequest(BaseModel):
    test_plan: Optional[str] = None
    callback_url: Optional[str] = None
    user_id: Optional[str] = "usr_default"
    environment: Optional[str] = "ci_cd"


class WebhookTestRequest(BaseModel):
    webhook_url: str


@router.get("/api/webhook/status")
def webhook_status():
    return {
        "status": "active",
        "architecture": {
            "receiver": "FastAPI Webhook Listener (/api/v1/webhook)",
            "queue": "Apache Kafka (topic: perfpilot-events)",
            "consumer_worker": "Worker Receiver Service (k8s/worker/worker.py)",
            "storage": "PostgreSQL (processed_events table)"
        },
        "endpoints": [
            "POST /api/webhook",
            "POST /api/v1/webhook",
            "POST /api/webhook/trigger",
            "POST /api/webhook/test-notification"
        ]
    }


# Standard webhook receiver routes supporting /api/webhook and /api/v1/webhook
@router.post("/api/v1/webhook")
@router.post("/api/v1/webhook/")
@router.post("/api/webhook")
@router.post("/api/webhook/")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    try:
        payload = await request.json()
    except Exception:
        payload = {}
        
    test_plan = payload.get("test_plan")
    user_id = payload.get("user_id", "usr_default")
    event_id = f"evt_{int(time.time())}_{uuid.uuid4().hex[:8]}"

    jmx_files = find_jmx_files() if os.path.exists(TESTPLAN_FOLDER) else []
    selected_jmx = test_plan or (jmx_files[0] if jmx_files else None)

    # 1. Publish incoming webhook message to Kafka queue
    published_to_kafka = publish_webhook_event(
        event_type="webhook.received",
        event_id=event_id,
        user_id=user_id,
        payload=payload
    )

    return {
        "status": "success",
        "event_id": event_id,
        "message": "Webhook payload received & forwarded to Kafka pipeline",
        "published_to_kafka": published_to_kafka,
        "selected_test_plan": selected_jmx,
        "processed_payload": payload
    }


@router.post("/api/webhook/test-notification")
def test_webhook(request: WebhookTestRequest):
    test_payload = {
        "event": "perfpilot.webhook.test",
        "status": "success",
        "message": "PerfPilot Webhook integration test passed successfully! 🚀",
        "sample_metrics": {
            "total_requests": 100,
            "error_rate": 0.0,
            "p95_response_time": 150,
            "throughput": 25.5
        }
    }
    success = send_webhook_notification(request.webhook_url, test_payload)
    if success:
        return {"status": "success", "message": f"Webhook payload delivered to {request.webhook_url}"}
    else:
        raise HTTPException(status_code=400, detail=f"Failed to deliver webhook payload to {request.webhook_url}")


@router.post("/api/webhook/trigger")
def trigger_webhook_test(request: WebhookTriggerRequest, background_tasks: BackgroundTasks):
    jmx_files = find_jmx_files() if os.path.exists(TESTPLAN_FOLDER) else []
    selected_jmx = request.test_plan or (jmx_files[0] if jmx_files else None)
    
    if not selected_jmx:
        raise HTTPException(status_code=400, detail="No JMX test plan specified and no default plan found.")
        
    jmx_path = os.path.join(TESTPLAN_FOLDER, selected_jmx)
    if not os.path.exists(jmx_path):
        raise HTTPException(status_code=404, detail=f"Test plan '{selected_jmx}' not found.")

    if not check_file_exists(JMETER_BIN):
        raise HTTPException(status_code=500, detail="JMeter binary not found at configured path.")

    test_name = os.path.splitext(selected_jmx)[0]
    execution_folder, report_folder, result_file, log_file = create_execution_folder(f"webhook_{test_name}")
    
    run_test_plan(jmx_path, result_file, report_folder)
    
    metrics = {}
    if os.path.exists(result_file):
        try:
            metrics = analyze_jtl(result_file)
            save_summary(metrics, execution_folder)
        except Exception as e:
            metrics = {"error": f"Failed to parse JTL: {str(e)}"}

    folder_basename = os.path.basename(execution_folder)
    event_id = f"evt_{int(time.time())}_{uuid.uuid4().hex[:8]}"
    
    payload = {
        "event": "perfpilot.execution.completed",
        "test_plan": selected_jmx,
        "execution_id": folder_basename,
        "environment": request.environment,
        "metrics": metrics,
        "report_url": f"/reports/{folder_basename}/report/index.html"
    }

    # Publish execution metrics to Kafka
    publish_webhook_event(
        event_type="perfpilot.execution.completed",
        event_id=event_id,
        user_id=request.user_id or "usr_default",
        payload=payload
    )

    if request.callback_url:
        background_tasks.add_task(send_webhook_notification, request.callback_url, payload)

    return {
        "status": "Triggered & Completed via Webhook",
        "event_id": event_id,
        "execution_name": folder_basename,
        "metrics": metrics,
        "pushed_to_kafka": True,
        "callback_sent": bool(request.callback_url)
    }
