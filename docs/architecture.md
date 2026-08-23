# Architecture Specifications — Distributed Job Scheduler

## 1. System Overview & Component Diagram

The **Distributed Job Scheduler** is a decoupled, production-inspired background processing system designed for high concurrency, fault tolerance, and clear operational visibility.

```text
                               ┌─────────────────────────┐
                               │   React 18 Dashboard    │
                               └────────────┬────────────┘
                                            │ REST APIs / Auth Token
                                            ▼
                               ┌─────────────────────────┐
                               │   FastAPI REST Engine   │
                               └────────────┬────────────┘
                                            │
                    ┌───────────────────────┴───────────────────────┐
                    ▼                                               ▼
         ┌─────────────────────┐                         ┌─────────────────────┐
         │ PostgreSQL Database │                         │  Scheduler Daemon   │
         └──────────┬──────────┘                         └──────────┬──────────┘
                    │                                               │
                    │      FOR UPDATE SKIP LOCKED Polling           │ Promotes Scheduled/Cron Jobs
                    └───────────────────────┬───────────────────────┘
                                            │
                                            ▼
                              ┌──────────────────────────┐
                              │  Worker Pool (N-Nodes)   │
                              │ ┌──────┐ ┌──────┐ ┌────┐ │
                              │ │ W-1  │ │ W-2  │ │W-3 │ │
                              │ └──────┘ └──────┘ └────┘ │
                              └──────────────────────────┘
```

---

## 2. Component Breakdown

### A. FastAPI REST API Service
- Exposes versioned REST APIs (`/api/v1`) with Pydantic v2 request/response validation.
- Implements JWT Authentication (`/api/v1/auth/login`) and Role-Based Access Control (RBAC).
- Features sliding-window Rate Limiting middleware (`RateLimiterMiddleware`).
- Handles job dispatches (Immediate, Delayed, Scheduled, Cron, Batch), queue management, worker monitoring, and DLQ retries.

### B. Distributed Worker System (`app/workers/worker.py`)
- Independent python worker process capable of scaling horizontally across multiple worker instances.
- **Atomic Job Claiming**: Executes `SELECT ... FOR UPDATE SKIP LOCKED` inside explicit database transactions to prevent race conditions.
- **Queue Concurrency Control**: Transactionally derives current `RUNNING` job counts per queue before claiming, ensuring that `concurrency_limit` is strictly respected under contention.
- **Heartbeat Thread**: Emits periodic heartbeats every 5 seconds to `worker_heartbeats` table.
- **Graceful Shutdown**: Intercepts `SIGINT` and `SIGTERM` signals to allow active jobs to finish before marking worker state `SHUTDOWN`.

### C. Scheduler Engine (`app/scheduler/scheduler.py`)
- Standalone background daemon process.
- Continuously scans `SCHEDULED` jobs and delayed jobs whose `execute_after <= current_time`, promoting them to `QUEUED`.
- Evaluates `croniter` expressions for recurring tasks and schedules the next execution instance safely without creating duplicate instances.
- Runs stale worker recovery passes to detect crashed workers (>30s missed heartbeats) and re-queue orphaned jobs.

### D. PostgreSQL Relational Database
- Acts as the central transaction coordinator and persistent state store.
- Provides row-level locking primitives (`FOR UPDATE SKIP LOCKED`) for lock-free atomic queue polling across multiple worker nodes.

---

## 3. Data & Lifecycle Flows

### Job Lifecycle State Machine

```text
     [CREATE JOB]
          │
          ├── Immediate ────────────► [QUEUED] ◄───────────────────────┐
          │                              │                             │
          └── Delayed/Scheduled/Cron ────┼──► [SCHEDULED]              │
                                         │         │ execute_after     │
                                         │         ▼                   │
                                         │    [Promoted by Scheduler]  │
                                         │                             │
                                         ▼ (Atomic Worker Claim)       │
                                     [CLAIMED]                         │
                                         │                             │
                                         ▼                             │
                                     [RUNNING]                         │
                                    /         \                        │
                             Success           Failure                 │
                               /                 \                     │
                              ▼                   ▼                    │
                        [COMPLETED]          [FAILED]                  │
                                                 │                     │
                                           Attempts < Max              │
                                          (Backoff Delay) ─────────────┘
                                                 │
                                           Attempts >= Max
                                                 │
                                                 ▼
                                       [DEAD LETTER QUEUE (DLQ)]
```

---

## 4. Concurrency & Locking Mechanics

When multiple worker processes poll for jobs simultaneously:

1. Worker `W1` opens a PostgreSQL transaction.
2. `W1` counts active `RUNNING` jobs for Queue `Q1`. If `running < concurrency_limit`:
3. `W1` issues query:
   ```sql
   SELECT * FROM jobs 
   WHERE queue_id = 1 AND status = 'QUEUED' AND (execute_after IS NULL OR execute_after <= NOW())
   ORDER BY priority DESC, created_at ASC 
   LIMIT 1 FOR UPDATE SKIP LOCKED;
   ```
4. PostgreSQL locks the candidate row `J1` for `W1`.
5. Worker `W2` executing the same query simultaneously **skips** `J1` immediately and locks candidate row `J2` or returns `None` without blocking.
6. `W1` updates `J1.status = 'RUNNING'`, records `JobExecution`, and commits transaction.

Result: Zero race conditions, zero duplicate claims, and zero lock blocking contention.
