from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.schema import UserRole, QueuePriority, RetryStrategy, JobStatus, JobType, WorkerStatus, DLQResolutionStatus

# User & Auth
class UserRegister(BaseModel):
    email: str
    password: str
    full_name: str
    role: Optional[UserRole] = UserRole.MEMBER

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: UserRole
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

# Project
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None

class ProjectResponse(BaseModel):
    id: int
    organization_id: int
    name: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Queue
class QueueCreate(BaseModel):
    project_id: int
    name: str
    priority: QueuePriority = QueuePriority.MEDIUM
    concurrency_limit: int = Field(default=5, ge=1, le=100)
    retry_strategy: RetryStrategy = RetryStrategy.EXPONENTIAL
    max_retries: int = Field(default=3, ge=0, le=10)
    base_backoff_seconds: int = Field(default=5, ge=1, le=3600)

class QueueUpdate(BaseModel):
    priority: Optional[QueuePriority] = None
    concurrency_limit: Optional[int] = Field(default=None, ge=1, le=100)
    retry_strategy: Optional[RetryStrategy] = None
    max_retries: Optional[int] = Field(default=None, ge=0, le=10)
    base_backoff_seconds: Optional[int] = Field(default=None, ge=1, le=3600)
    is_paused: Optional[bool] = None

class QueueResponse(BaseModel):
    id: int
    project_id: int
    name: str
    priority: QueuePriority
    concurrency_limit: int
    retry_strategy: RetryStrategy
    max_retries: int
    base_backoff_seconds: int
    is_paused: bool
    created_at: datetime
    active_jobs_count: Optional[int] = 0
    queued_jobs_count: Optional[int] = 0
    completed_jobs_count: Optional[int] = 0
    failed_jobs_count: Optional[int] = 0

    class Config:
        from_attributes = True

# Jobs
class JobCreate(BaseModel):
    queue_id: int
    task_type: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    priority: int = Field(default=50, ge=1, le=100)
    job_type: JobType = JobType.IMMEDIATE
    delay_seconds: Optional[int] = None
    scheduled_at: Optional[datetime] = None
    cron_expression: Optional[str] = None
    idempotency_key: Optional[str] = None
    max_retries: Optional[int] = None

class BatchJobCreate(BaseModel):
    queue_id: int
    task_type: str
    batch_items: List[Dict[str, Any]]
    priority: int = Field(default=50, ge=1, le=100)

class JobResponse(BaseModel):
    id: int
    queue_id: int
    project_id: int
    task_type: str
    payload: Dict[str, Any]
    priority: int
    status: JobStatus
    job_type: JobType
    execute_after: Optional[datetime]
    cron_expression: Optional[str]
    batch_id: Optional[str]
    idempotency_key: Optional[str]
    attempts: int
    max_retries: int
    last_error: Optional[str]
    claimed_by_worker_id: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class JobExecutionResponse(BaseModel):
    id: int
    job_id: int
    worker_id: str
    status: JobStatus
    attempt_number: int
    started_at: datetime
    finished_at: Optional[datetime]
    error_message: Optional[str]

    class Config:
        from_attributes = True

class JobLogResponse(BaseModel):
    id: int
    job_id: int
    execution_id: Optional[int]
    log_level: str
    message: str
    timestamp: datetime

    class Config:
        from_attributes = True

# Worker
class WorkerResponse(BaseModel):
    id: str
    worker_name: str
    status: WorkerStatus
    hostname: str
    pid: int
    active_jobs_count: int
    processed_jobs_count: int
    last_heartbeat: datetime
    started_at: datetime

    class Config:
        from_attributes = True

# Dead Letter Queue
class DeadLetterJobResponse(BaseModel):
    id: int
    job_id: int
    queue_id: int
    task_type: str
    payload: Dict[str, Any]
    final_error: str
    total_attempts: int
    failed_at: datetime
    worker_id: Optional[str]
    ai_summary: Optional[str]
    resolution_status: DLQResolutionStatus

    class Config:
        from_attributes = True

# Metrics & Summary
class MetricsResponse(BaseModel):
    total_jobs: int
    queued_jobs: int
    running_jobs: int
    completed_jobs: int
    failed_jobs: int
    dead_letter_jobs: int
    active_workers: int
    stale_workers: int
    total_queues: int
    throughput_per_minute: float
    success_rate_percentage: float
