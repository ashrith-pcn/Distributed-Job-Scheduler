# 25-Step Comprehensive Demonstration Script

This document details the exact **25-Step Demonstration Scenario** to showcase the Distributed Job Scheduler system during evaluation or live interview presentation.

---

## 📋 Step-by-Step Demonstration Scenario

1. **Launch Dashboard**: Open [http://localhost:80](http://localhost:80) (or `http://localhost:5173` in dev mode). The Auth Modal appears.
2. **Login as Admin**: Click **"Admin"** quick-fill button (`admin@codity.ai`) and click **Sign In**.
3. **Overview Dashboard**: Observe the **Overview Dashboard** displaying system metrics (Total Jobs, Queued & Active, Completed, DLQ count, Throughput, and Active Workers).
4. **Seed Demo Data**: Click **"Seed Demo Data"** in the top navbar. The system populates sample organizations, projects (`E-Commerce Platform`), 3 queues (`email-processing`, `report-generation`, `notifications`), and sample background jobs.
5. **Inspect Queues Manager**: Click **"Queues Manager"** in the sidebar. View queue priorities (`HIGH`, `MEDIUM`, `CRITICAL`), concurrency limits (`5`, `2`, `10`), and status badges.
6. **Create a Queue**: Click **"Create Queue"**. Enter Queue Name `payment-webhooks`, Priority `CRITICAL`, Concurrency Limit `3`, Retry Strategy `EXPONENTIAL`. Click **Create Queue**.
7. **Configure Concurrency**: Click **"Edit"** on `email-processing`. Change Concurrency Limit from `5` to `2`. Click **Save Changes**.
8. **Pause Queue**: Click **"Pause"** on `email-processing`. Verify status badge changes to `PAUSED`.
9. **Dispatch Job to Paused Queue**: Navigate to **"Jobs Explorer"** ➔ Click **"Dispatch New Job"**. Select Queue `email-processing`, Task `SEND_EMAIL`. Click **Dispatch Job**.
10. **Verify Paused State**: Observe job remains in `QUEUED` state because the queue is paused and workers will not claim jobs from paused queues.
11. **Resume Queue**: Return to **"Queues Manager"** ➔ Click **"Resume"** on `email-processing`.
12. **Start Multiple Worker Instances**: Launch background workers via command line (from `backend/` directory: `python -m app.workers.worker worker-1`, `python -m app.workers.worker worker-2`, `python -m app.workers.worker worker-3`).
13. **Worker Monitor View**: Navigate to **"Worker Monitor"**. Observe active worker cards showing PIDs, hostnames, and live heartbeats.
14. **Watch Workers Claim Jobs**: Watch active workers claim candidate jobs atomically from `email-processing` up to concurrency limit `2`.
15. **Show Concurrent Execution**: Notice `worker-1` and `worker-2` executing jobs simultaneously while respect for concurrency limits is strictly maintained.
16. **Job Lifecycle Timeline**: Click **"View Timeline"** on a job. Inspect the attempt history (`QUEUED` ➔ `RUNNING` ➔ `COMPLETED`) and execution logs.
17. **Trigger Failing Job**: Click **"Dispatch New Job"**. Select Task `SIMULATE_FAILURE`, Payload `{"error_message": "External payment gateway timeout"}`. Set Max Retries = 3. Click **Dispatch Job**.
18. **Show Retry Attempts**: Observe Attempt 1 fails (`FAILED`). The job is re-queued with `execute_after` set using **Exponential Backoff** delay.
19. **Observe Backoff Delay**: Attempt 2 runs after backoff delay and fails. Attempt 3 runs and fails.
20. **Exhaust Retries ➔ Dead Letter Queue**: After Attempt 3 fails, observe status changes to `DEAD_LETTER`.
21. **Inspect Dead Letter Queue (DLQ)**: Click **"Dead Letter Queue"** in the sidebar. View permanently failed job DLQ entry.
22. **AI Failure Summary**: Click **"Inspect / AI Diagnostic"**. Observe AI-generated / Heuristic Failure Summary breaking down (1) Likely Cause, (2) Affected Component, and (3) Actionable Remediation.
23. **Retry DLQ Job**: Click **"Re-Queue Job Now"**. Verify the job is re-queued for clean execution.
24. **Demonstrate RBAC**: Log out. Click **"Viewer"** quick-fill button and log in. Attempt to pause a queue or dispatch a job. Verify action is blocked with HTTP 403 Forbidden.
25. **Final System Health Check**: Return to Overview Dashboard. Observe updated metrics: 100% completion status, active worker heartbeats, and zero error state!
