# Design Decisions & Trade-Off Analysis

This document explains the technical trade-offs and architectural decisions made for the **Distributed Job Scheduler** project.

---

## 1. Primary Technology Choices

### A. Why Python + FastAPI?
- **Decision**: Python 3.11/3.14 with FastAPI and SQLAlchemy 2.0.
- **Rationale**: FastAPI provides high-performance asynchronous HTTP routing, automatic OpenAPI specification generation, and Pydantic v2 data validation. Python's rich ecosystem allows simple integration of background workers, cron parsing (`croniter`), and AI failure analysis.
- **Alternative Rejected**: Node.js/Express (less structured ORM ecosystem for row-level DB lock orchestration) and Go (higher boilerplate for rapid task handler registration and AI integrations).

### B. Why PostgreSQL for Job Queuing?
- **Decision**: PostgreSQL with `FOR UPDATE SKIP LOCKED`.
- **Rationale**: PostgreSQL provides transactional row-level locking natively (`FOR UPDATE SKIP LOCKED`). This allows background workers to poll queues atomically without lock-blocking or race conditions. Storing jobs in relational tables guarantees persistent state durability, transaction safety, structured indexing, and straightforward execution logging without requiring an external broker.
- **Alternative Rejected**: Redis / BullMQ or RabbitMQ (added external infrastructure dependencies, volatile memory storage without disk persistence setup, and lack of relational foreign key joins for user/project/organization hierarchy).

---

## 2. Concurrency & Reliability Decisions

### A. Why `FOR UPDATE SKIP LOCKED`?
- **Problem**: In naive distributed worker polling (`SELECT job WHERE status = 'QUEUED'` followed by `UPDATE job SET status = 'RUNNING'`), two worker nodes can select the exact same job row simultaneously, causing duplicate execution.
- **Solution**: PostgreSQL `FOR UPDATE SKIP LOCKED` locks the target candidate row inside an explicit transaction. Other concurrent workers automatically skip locked rows without waiting, achieving zero duplicate claims and zero lock contention overhead.

### B. Transactional Queue Concurrency Enforcement
- **Problem**: If active running count is maintained merely in a loose counter, race conditions between workers claiming jobs simultaneously could breach the queue's `concurrency_limit`.
- **Solution**: Worker claiming transactionally derives the active running job count (`SELECT COUNT(*) FROM jobs WHERE queue_id = :qid AND status = 'RUNNING'`) under database lock before issuing the `FOR UPDATE SKIP LOCKED` query.

### C. Why Polling instead of WebSockets/Event Bus?
- **Decision**: Polling queues with configurable interval (1s worker poll, 3s dashboard refresh).
- **Rationale**: Polling is stateless, horizontally scalable, resilient to temporary network drops, and significantly simpler to reason about. It eliminates connection state synchronization bugs across multi-instance worker processes.

---

## 3. Rejected Over-Engineering (Why NOT Kafka, Kubernetes, or Redis?)

| Technology | Reason for Rejection | Better Alternative Used |
| --- | --- | --- |
| **Apache Kafka** | Extreme complexity, partition rebalancing overhead, lack of individual record update/retry semantics for delayed job scheduling. | PostgreSQL relational tables with composite query indexes. |
| **Kubernetes** | Excessive cluster management overhead for local/intern evaluation. | Docker Compose multi-container orchestrator. |
| **Redis / Celery** | Extra memory-cache dependency; Celery tasks execute arbitrary code which poses security vulnerabilities. | Registered task handler registry mapping explicit `task_type` strings to safe functions. |
| **Microservice Explosion** | Unnecessary network latency, RPC overhead, and fragmented deployment complexity. | Modular monolith (FastAPI API + decoupled Python Worker processes + PostgreSQL DB). |

---

## 4. Bonus Features Selection

Selected **exactly THREE** bonus features matching project evaluation strengths:

1. **Role-Based Access Control (RBAC)**: Protects administrative operations (`ADMIN`, `MEMBER`, `VIEWER`).
2. **API Rate Limiting**: Protects backend APIs against DDoS and polling overload (100 req/min).
3. **AI-Generated Failure Summaries**: Diagnoses Dead Letter Queue entries using LLM API with deterministic local heuristic analysis fallback when API key is unconfigured.
