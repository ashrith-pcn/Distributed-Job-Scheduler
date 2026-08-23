import os
import logging
from typing import Dict, Any, Optional
import requests
from app.core.config import settings

logger = logging.getLogger("scheduler.ai_summary")

def generate_failure_summary(
    task_type: str,
    final_error: str,
    total_attempts: int,
    payload: Dict[str, Any],
    worker_id: Optional[str] = None
) -> str:
    """
    Failure Summary Service (Bonus Feature #3).
    If AI_API_KEY is configured, calls LLM API.
    Otherwise, executes local deterministic heuristic diagnostic engine.
    """
    if settings.AI_API_KEY:
        try:
            # Simple OpenAI / Gemini compatible API call wrapper if API key present
            prompt = (
                f"Analyze this background job failure for job type '{task_type}':\n"
                f"- Error: {final_error}\n"
                f"- Attempts: {total_attempts}\n"
                f"- Payload: {payload}\n"
                f"- Worker: {worker_id or 'Unknown'}\n\n"
                "Provide a 2-3 sentence concise breakdown: (1) Likely Cause, (2) Affected Component, (3) Suggested Fix."
            )
            
            # Request to Gemini / OpenAI endpoint
            headers = {"Authorization": f"Bearer {settings.AI_API_KEY}", "Content-Type": "application/json"}
            url = "https://api.openai.com/v1/chat/completions"
            data = {
                "model": "gpt-3.5-turbo",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 150
            }
            resp = requests.post(url, json=data, headers=headers, timeout=5)
            if resp.status_code == 200:
                result = resp.json()
                return result["choices"][0]["message"]["content"].strip()
        except Exception as e:
            logger.warning(f"AI API request failed or timed out. Falling back to local heuristic summary. Error: {e}")

    # Local Deterministic Heuristic Engine Fallback
    return _generate_local_heuristic_summary(task_type, final_error, total_attempts, payload, worker_id)

def _generate_local_heuristic_summary(
    task_type: str,
    final_error: str,
    total_attempts: int,
    payload: Dict[str, Any],
    worker_id: Optional[str]
) -> str:
    error_lower = final_error.lower()
    
    if "simulated" in error_lower or "test" in error_lower:
        cause = "Synthetic error triggered by test payload SIMULATE_FAILURE handler."
        remediation = "This job was submitted intentionally for retry & DLQ verification. No action required."
    elif "timeout" in error_lower or "timed out" in error_lower:
        cause = f"Job execution exceeded latency threshold on worker '{worker_id or 'worker'}'."
        remediation = "Consider increasing job execution timeout, optimizing payload size, or allocating more worker capacity."
    elif "connection" in error_lower or "refused" in error_lower or "unreachable" in error_lower:
        cause = "Network connection refusal or target endpoint unavailability during task execution."
        remediation = "Check external service health, network firewalls, and retry queue configuration."
    elif "keyerror" in error_lower or "missing" in error_lower:
        cause = "Invalid payload schema or missing required parameter fields."
        remediation = "Inspect the job payload structure and ensure all required fields for handler match schema specs."
    else:
        cause = f"Task execution error occurred: '{final_error}'."
        remediation = "Inspect worker application logs and verify handler payload input before manually triggering a retry from the DLQ dashboard."

    return (
        f"🤖 Diagnostic Summary (Heuristic Analysis):\n"
        f"• Likely Cause: {cause}\n"
        f"• Task & Attempts: '{task_type}' failed after {total_attempts} attempt(s) on worker '{worker_id or 'unknown'}'.\n"
        f"• Actionable Fix: {remediation}"
    )
