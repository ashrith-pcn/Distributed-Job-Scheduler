# REST API Specifications & OpenAPI Guide

## 1. Base URL & Authentication

- **Base URL**: `http://localhost:8000/api/v1`
- **Swagger Interactive OpenAPI Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Authentication**: Bearer Token (JWT in `Authorization: Bearer <token>` header).

---

## 2. Rate Limiting Headers

Every API response includes rate limiting telemetry headers:

| Header | Description |
| --- | --- |
| `X-RateLimit-Limit` | Maximum allowed requests per minute (Default: `100`). |
| `X-RateLimit-Remaining` | Remaining request quota in current 60s sliding window. |

HTTP Status `429 Too Many Requests` is returned when threshold is breached.

---

## 3. Core API Endpoints

### A. Authentication & User Profile

| Method | Endpoint | Access Role | Description |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | Public | Register new user account with role selection. |
| `POST` | `/auth/login` | Public | Authenticate user and return JWT bearer token. |
| `GET` | `/auth/me` | Authenticated | Retrieve current user profile and role details. |

### B. Project & Queue Management

| Method | Endpoint | Access Role | Description |
| --- | --- | --- | --- |
| `POST` | `/projects` | ADMIN, MEMBER | Create new project. |
| `GET` | `/projects` | All Roles | List all projects. |
| `POST` | `/queues` | ADMIN, MEMBER | Create job queue with priority & concurrency limit. |
| `GET` | `/queues` | All Roles | List queues with active/queued/completed stats. |
| `PATCH` | `/queues/{id}` | ADMIN, MEMBER | Update queue priority or concurrency limit. |
| `POST` | `/queues/{id}/pause` | ADMIN, MEMBER | Pause queue (halts job claiming). |
| `POST` | `/queues/{id}/resume` | ADMIN, MEMBER | Resume queue processing. |

### C. Jobs Dispatch & Explorer

| Method | Endpoint | Access Role | Description |
| --- | --- | --- | --- |
| `POST` | `/jobs` | ADMIN, MEMBER | Dispatch Immediate, Delayed, Scheduled, or Cron job. |
| `POST` | `/jobs/batch` | ADMIN, MEMBER | Dispatch batch of jobs (e.g. 100 or 10,000 items). |
| `GET` | `/jobs` | All Roles | List jobs with pagination (`page`, `page_size`) & filters. |
| `GET` | `/jobs/{id}` | All Roles | Get job details. |
| `GET` | `/jobs/{id}/executions` | All Roles | Retrieve execution attempt history timeline. |
| `GET` | `/jobs/{id}/logs` | All Roles | Retrieve execution system log messages. |
| `POST` | `/jobs/{id}/retry` | ADMIN, MEMBER | Manually re-queue a failed job. |

### D. Dead Letter Queue & AI Failure Summaries

| Method | Endpoint | Access Role | Description |
| --- | --- | --- | --- |
| `GET` | `/dlq` | All Roles | List permanently failed jobs in Dead Letter Queue. |
| `POST` | `/dlq/{id}/retry` | ADMIN, MEMBER | Re-queue job from DLQ back to QUEUED status. |
| `POST` | `/dlq/{id}/generate-summary` | All Roles | Trigger AI / Heuristic diagnostic failure summary. |

### E. Worker Monitoring & Observability

| Method | Endpoint | Access Role | Description |
| --- | --- | --- | --- |
| `GET` | `/workers` | All Roles | List registered background workers & heartbeats. |
| `GET` | `/metrics` | All Roles | System health, throughput, success rate stats. |
| `POST` | `/seed-demo-data` | All Roles | Seed complete demo organization, queues & jobs. |
