# Distributed Job Scheduler — Codity.AI Intern Assignment

A production-inspired **Distributed Job Scheduler** built with **Python (FastAPI + SQLAlchemy + PostgreSQL)**, multi-instance background **Workers** using database-level atomic job claiming (`FOR UPDATE SKIP LOCKED`), a **Scheduler Engine** (handling delayed, cron, and batch jobs), a **React + TypeScript Web Dashboard**, **Role-Based Access Control (RBAC)**, **API Rate Limiting**, and **AI Failure Summaries** with local heuristic fallback.

---

## 🌟 Key Architecture & Technical Highlights

1. **Atomic Job Claiming (`FOR UPDATE SKIP LOCKED`)**:
   - Uses PostgreSQL transactional row locking to prevent concurrent workers from claiming the same queued job.
   - Derives queue concurrency counts transactionally inside claiming transactions to enforce strict queue `concurrency_limit` bounds under high contention.

2. **Distributed Worker System**:
   - Supports multi-instance workers running simultaneously across host machines or Docker containers.
   - Periodic heartbeats every 5 seconds to detect stale worker instances (>30s missed heartbeats).
   - Automatic re-queueing of orphaned jobs claimed by crashed or stale workers.
   - Graceful shutdown handling (`SIGINT`/`SIGTERM`) allowing active jobs to complete cleanly before process exit.

3. **Job Types & Lifecycle**:
   - **Job Types**: Immediate, Delayed (`execute_after`), Scheduled, Recurring Cron (`croniter`), and Batch processing.
   - **Complete Lifecycle**: `QUEUED` ➔ `SCHEDULED` ➔ `CLAIMED` ➔ `RUNNING` ➔ `COMPLETED` / `FAILED` ➔ `RETRY` ➔ `DEAD_LETTER`.

4. **Retry Strategies & Dead Letter Queue (DLQ)**:
   - Configurable per-queue retry policies: **Fixed Delay**, **Linear Backoff**, and **Exponential Backoff**.
   - Automatic transition to Dead Letter Queue (DLQ) upon reaching `max_retries`.
   - **AI-Generated Failure Summaries** (Bonus #3) with local deterministic heuristic fallback when external LLM API key is unconfigured.

5. **Exactly Three Bonus Features**:
   - 🛡️ **Role-Based Access Control (RBAC)**: `ADMIN`, `MEMBER`, and `VIEWER` roles enforced via FastAPI dependencies.
   - ⚡ **API Rate Limiting**: Sliding window rate limiter middleware (100 req/min).
   - 🤖 **AI Failure Summaries**: Automated diagnostic failure analysis for Dead Letter Queue entries.

---

## 🏗️ System Architecture

```text
                    ┌──────────────────┐
                    │   React Frontend │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │   FastAPI API    │
                    └────────┬─────────┘
                             │
                  ┌──────────┴──────────┐
                  ▼                     ▼
          ┌──────────────┐      ┌──────────────┐
          │ PostgreSQL   │      │ Scheduler    │
          └──────┬───────┘      └──────┬───────┘
                 │                     │
                 └──────────┬──────────┘
                            ▼
                    ┌───────────────┐
                    │     Queues    │
                    └───────┬───────┘
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
         ┌─────────┐   ┌─────────┐   ┌─────────┐
         │Worker 1 │   │Worker 2 │   │Worker 3 │
         └─────────┘   └─────────┘   └─────────┘
              │             │             │
              └─────────────┼─────────────┘
                            ▼
                    Job Execution
```

---

## 🚀 Quickstart & Setup Guide

### Option 1: Run with Docker Compose (Recommended)

```bash
# 1. Clone repository
git clone https://github.com/ashrith-pcn/Distributed-Job-Scheduler.git
cd "Distributed-Job-Scheduler"

# 2. Launch complete stack (PostgreSQL + FastAPI + Scheduler + 3 Workers + React Frontend)
docker compose up --build
```

- **React Dashboard**: [http://localhost:80](http://localhost:80)
- **FastAPI OpenAPI Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

### Option 2: Run Locally (Standalone Mode)

#### 1. Backend Setup
```bash
# Create and activate virtual environment (from project root)
python -m venv venv
.\venv\Scripts\activate  # On Windows
# source venv/bin/activate  # On Linux/macOS

# Install dependencies
pip install -r backend/requirements.txt

# Navigate to backend/ directory and start FastAPI server
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. Start Worker & Scheduler Processes
```bash
# Terminal 2: Start Scheduler Daemon (from backend/ directory)
cd backend
python -m app.scheduler.scheduler

# Terminal 3: Start Worker Instance 1 (from backend/ directory)
cd backend
python -m app.workers.worker worker-1

# Terminal 4: Start Worker Instance 2 (from backend/ directory)
cd backend
python -m app.workers.worker worker-2

# Terminal 5: Start Worker Instance 3 (from backend/ directory)
cd backend
python -m app.workers.worker worker-3
```

#### 3. Frontend Setup
```bash
# From project root directory
cd frontend
npm install
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 🧪 Running Automated Tests

The test suite covers unit tests, REST API integration, RBAC, retry policies, DLQ transitions, and a **100 jobs + 5 concurrent worker threads** concurrency benchmark.

```bash
# Run full pytest suite
.\venv\Scripts\pytest -v
```

---

## 📚 Technical Documentation Sitemap

- [Architecture Guide](docs/architecture.md)
- [Database Schema & ER Diagram](docs/database.md)
- [REST API Specifications](docs/api.md)
- [Design Decisions & Trade-offs](docs/design-decisions.md)
- [25-Step Demonstration Scenario](docs/demo.md)
