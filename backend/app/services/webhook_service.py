import json
import logging
import urllib.request
import urllib.error
from typing import Optional


def send_webhook_notification(webhook_url: str, payload: dict) -> bool:
    """Send an outbound HTTP POST webhook notification with execution results."""
    if not webhook_url:
        return False

    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            webhook_url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "PerfPilot-Webhook/1.0"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            logging.info(f"[Webhook] Sent successfully to {webhook_url}, status: {response.status}")
            return response.status in (200, 201, 202, 204)
    except urllib.error.URLError as e:
        logging.error(f"[Webhook Error] Failed to reach {webhook_url}: {e.reason}")
        return False
    except Exception as e:
        logging.error(f"[Webhook Error] Unexpected error sending webhook: {str(e)}")
        return False
