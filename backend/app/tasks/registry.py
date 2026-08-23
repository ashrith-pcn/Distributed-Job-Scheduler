import time
import logging
from typing import Dict, Any, Callable

logger = logging.getLogger("scheduler.tasks")

class TaskExecutionError(Exception):
    """Custom exception raised when a registered task handler fails."""
    pass

def handle_send_email(payload: Dict[str, Any]) -> Dict[str, Any]:
    recipient = payload.get("to", "user@example.com")
    subject = payload.get("subject", "Notification")
    logger.info(f"[Task: SEND_EMAIL] Sending email to {recipient} with subject '{subject}'...")
    time.sleep(0.5)
    return {"status": "sent", "recipient": recipient, "subject": subject}

def handle_generate_report(payload: Dict[str, Any]) -> Dict[str, Any]:
    report_id = payload.get("report_id", 101)
    format_type = payload.get("format", "PDF")
    logger.info(f"[Task: GENERATE_REPORT] Generating {format_type} report #{report_id}...")
    time.sleep(1.0)
    return {"status": "generated", "report_id": report_id, "url": f"https://storage.internal/reports/{report_id}.{format_type.lower()}"}

def handle_process_data(payload: Dict[str, Any]) -> Dict[str, Any]:
    records_count = payload.get("records_count", 500)
    logger.info(f"[Task: PROCESS_DATA] Processing batch of {records_count} records...")
    time.sleep(0.8)
    return {"status": "processed", "records_processed": records_count}

def handle_send_notification(payload: Dict[str, Any]) -> Dict[str, Any]:
    user_id = payload.get("user_id", 1)
    message = payload.get("message", "Hello!")
    logger.info(f"[Task: SEND_NOTIFICATION] Dispatching push notification to User #{user_id}...")
    time.sleep(0.3)
    return {"status": "delivered", "user_id": user_id}

def handle_simulate_failure(payload: Dict[str, Any]) -> Dict[str, Any]:
    error_message = payload.get("error_message", "Simulated task failure for testing retry & DLQ logic")
    logger.error(f"[Task: SIMULATE_FAILURE] Intentionally triggering error: {error_message}")
    time.sleep(0.3)
    raise TaskExecutionError(error_message)


TASK_REGISTRY: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {
    "SEND_EMAIL": handle_send_email,
    "GENERATE_REPORT": handle_generate_report,
    "PROCESS_DATA": handle_process_data,
    "SEND_NOTIFICATION": handle_send_notification,
    "SIMULATE_FAILURE": handle_simulate_failure,
}

def execute_task(task_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Execute a registered task handler safely by task_type."""
    if task_type not in TASK_REGISTRY:
        raise TaskExecutionError(f"Unknown task type '{task_type}'. Registered tasks: {list(TASK_REGISTRY.keys())}")
    
    handler = TASK_REGISTRY[task_type]
    return handler(payload)
