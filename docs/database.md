# Database Specifications & Schema Design — Distributed Job Scheduler

## 1. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--o{ ORGANIZATION_MEMBERS : belongs_to
    ORGANIZATIONS ||--o{ ORGANIZATION_MEMBERS : has
    ORGANIZATIONS ||--o{ PROJECTS : owns
    PROJECTS ||--o{ QUEUES : contains
    PROJECTS ||--o{ JOBS : contains
    QUEUES ||--o{ JOBS : holds
    QUEUES ||--o{ RETRY_POLICIES : configures
    JOBS ||--o{ JOB_EXECUTIONS : records
    JOBS ||--o{ JOB_LOGS : emits
    JOBS ||--o{ DEAD_LETTER_JOBS : generates
    WORKERS ||--o{ WORKER_HEARTBEATS : sends

    USERS {
        int id PK
        string email UK
        string password_hash
        string full_name
        enum role
        datetime created_at
    }

    ORGANIZATIONS {
        int id PK
        string name
        datetime created_at
    }

    PROJECTS {
        int id PK
        int organization_id FK
        string name
        text description
        datetime created_at
    }

    QUEUES {
        int id PK
        int project_id FK
        string name
        enum priority
        int concurrency_limit
        enum retry_strategy
        int max_retries
        boolean is_paused
    }

    JOBS {
        int id PK
        int queue_id FK
        int project_id FK
        string task_type
        json payload
        int priority
        enum status
        enum job_type
        datetime execute_after
        string cron_expression
        int attempts
        int max_retries
        string claimed_by_worker_id
    }

    JOB_EXECUTIONS {
        int id PK
        int job_id FK
        string worker_id
        enum status
        int attempt_number
        datetime started_at
        datetime finished_at
        text error_message
    }

    WORKERS {
        string id PK
        string worker_name
        enum status
        string hostname
        int pid
        int active_jobs_count
        datetime last_heartbeat
    }

    DEAD_LETTER_JOBS {
        int id PK
        int job_id FK
        int queue_id FK
        string task_type
        json payload
        text final_error
        int total_attempts
        text ai_summary
        enum resolution_status
    }
```

---

## 2. Table Definitions & Key Constraints

### A. `users` Table
- **Primary Key**: `id` (Auto-increment integer)
- **Unique Constraints**: `email`
- **Columns**: `id`, `email`, `password_hash`, `full_name`, `role` (`ADMIN`, `MEMBER`, `VIEWER`), `created_at`, `updated_at`.

### B. `queues` Table
- **Primary Key**: `id`
- **Foreign Key**: `project_id` ➔ `projects.id` (ON DELETE CASCADE)
- **Unique Constraint**: `(project_id, name)`
- **Columns**: `id`, `project_id`, `name`, `priority` (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), `concurrency_limit`, `retry_strategy`, `max_retries`, `base_backoff_seconds`, `is_paused`, `created_at`, `updated_at`.

### C. `jobs` Table (Central Entity)
- **Primary Key**: `id`
- **Foreign Keys**: `queue_id` ➔ `queues.id` (ON DELETE CASCADE), `project_id` ➔ `projects.id` (ON DELETE CASCADE)
- **Indexes**:
  - `idx_jobs_claim_polling`: Composite index on `(status, execute_after, priority, created_at)` for instant worker polling performance.
  - `idx_jobs_queue_status`: Composite index on `(queue_id, status)` for fast active concurrency counts.
  - `idx_jobs_batch_id`: Index on `batch_id` for batch query lookups.
  - `idx_jobs_idempotency_key`: Index on `idempotency_key` for deduplication.

### D. `job_executions` Table
- **Primary Key**: `id`
- **Foreign Key**: `job_id` ➔ `jobs.id` (ON DELETE CASCADE)
- **Columns**: `id`, `job_id`, `worker_id`, `status`, `attempt_number`, `started_at`, `finished_at`, `error_message`, `execution_logs`.

### E. `dead_letter_jobs` Table
- **Primary Key**: `id`
- **Foreign Keys**: `job_id` ➔ `jobs.id` (ON DELETE CASCADE), `queue_id` ➔ `queues.id` (ON DELETE CASCADE)
- **Columns**: `id`, `job_id`, `queue_id`, `task_type`, `payload`, `final_error`, `total_attempts`, `failed_at`, `worker_id`, `ai_summary`, `resolution_status`.
