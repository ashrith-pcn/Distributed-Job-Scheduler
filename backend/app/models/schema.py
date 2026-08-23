import enum
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum, JSON, Index, UniqueConstraint, Table
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"
    VIEWER = "VIEWER"

class QueuePriority(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class RetryStrategy(str, enum.Enum):
    FIXED = "FIXED"
    LINEAR = "LINEAR"
    EXPONENTIAL = "EXPONENTIAL"

class JobStatus(str, enum.Enum):
    QUEUED = "QUEUED"
    SCHEDULED = "SCHEDULED"
    CLAIMED = "CLAIMED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    DEAD_LETTER = "DEAD_LETTER"

class JobType(str, enum.Enum):
    IMMEDIATE = "IMMEDIATE"
    DELAYED = "DELAYED"
    SCHEDULED = "SCHEDULED"
    RECURRING = "RECURRING"
    BATCH = "BATCH"

class WorkerStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    IDLE = "IDLE"
    STALE = "STALE"
    SHUTDOWN = "SHUTDOWN"

class DLQResolutionStatus(str, enum.Enum):
    UNRESOLVED = "UNRESOLVED"
    RETRIED = "RETRIED"
    DISCARDED = "DISCARDED"


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.MEMBER, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    organization_memberships = relationship("OrganizationMember", back_populates="user", cascade="all, delete-orphan")


class Organization(Base):
    __tablename__ = "organizations"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    projects = relationship("Project", back_populates="organization", cascade="all, delete-orphan")
    members = relationship("OrganizationMember", back_populates="organization", cascade="all, delete-orphan")


class OrganizationMember(Base):
    __tablename__ = "organization_members"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.MEMBER, nullable=False)

    user = relationship("User", back_populates="organization_memberships")
    organization = relationship("Organization", back_populates="members")


class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    organization = relationship("Organization", back_populates="projects")
    queues = relationship("Queue", back_populates="project", cascade="all, delete-orphan")
    jobs = relationship("Job", back_populates="project", cascade="all, delete-orphan")


class Queue(Base):
    __tablename__ = "queues"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    priority = Column(Enum(QueuePriority), default=QueuePriority.MEDIUM, nullable=False)
    concurrency_limit = Column(Integer, default=5, nullable=False)
    retry_strategy = Column(Enum(RetryStrategy), default=RetryStrategy.EXPONENTIAL, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    base_backoff_seconds = Column(Integer, default=5, nullable=False)
    is_paused = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    project = relationship("Project", back_populates="queues")
    jobs = relationship("Job", back_populates="queue", cascade="all, delete-orphan")
    retry_policies = relationship("RetryPolicy", back_populates="queue", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("project_id", "name", name="uix_project_queue_name"),
    )


class RetryPolicy(Base):
    __tablename__ = "retry_policies"
    
    id = Column(Integer, primary_key=True, index=True)
    queue_id = Column(Integer, ForeignKey("queues.id", ondelete="CASCADE"), nullable=False, index=True)
    strategy_type = Column(Enum(RetryStrategy), default=RetryStrategy.EXPONENTIAL, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    base_delay_seconds = Column(Integer, default=5, nullable=False)
    max_delay_seconds = Column(Integer, default=300, nullable=False)

    queue = relationship("Queue", back_populates="retry_policies")


class Job(Base):
    __tablename__ = "jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    queue_id = Column(Integer, ForeignKey("queues.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    task_type = Column(String(255), nullable=False, index=True)
    payload = Column(JSON, default=dict, nullable=False)
    priority = Column(Integer, default=50, nullable=False, index=True) # Higher number = higher priority
    status = Column(Enum(JobStatus), default=JobStatus.QUEUED, nullable=False, index=True)
    job_type = Column(Enum(JobType), default=JobType.IMMEDIATE, nullable=False)
    
    execute_after = Column(DateTime(timezone=True), nullable=True, index=True)
    cron_expression = Column(String(100), nullable=True)
    batch_id = Column(String(100), nullable=True, index=True)
    idempotency_key = Column(String(255), nullable=True, index=True)
    
    attempts = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    last_error = Column(Text, nullable=True)
    claimed_by_worker_id = Column(String(255), nullable=True, index=True)
    
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    queue = relationship("Queue", back_populates="jobs")
    project = relationship("Project", back_populates="jobs")
    executions = relationship("JobExecution", back_populates="job", cascade="all, delete-orphan")
    logs = relationship("JobLog", back_populates="job", cascade="all, delete-orphan")
    dead_letter_entries = relationship("DeadLetterJob", back_populates="job", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_jobs_claim_polling", "status", "execute_after", "priority", "created_at"),
        Index("idx_jobs_queue_status", "queue_id", "status"),
    )


class JobExecution(Base):
    __tablename__ = "job_executions"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    worker_id = Column(String(255), nullable=False, index=True)
    status = Column(Enum(JobStatus), nullable=False)
    attempt_number = Column(Integer, nullable=False)
    started_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    execution_logs = Column(JSON, default=list, nullable=False)

    job = relationship("Job", back_populates="executions")


class Worker(Base):
    __tablename__ = "workers"
    
    id = Column(String(255), primary_key=True) # e.g. "worker-hostname-1"
    worker_name = Column(String(255), nullable=False)
    status = Column(Enum(WorkerStatus), default=WorkerStatus.ACTIVE, nullable=False, index=True)
    hostname = Column(String(255), nullable=False)
    pid = Column(Integer, nullable=False)
    active_jobs_count = Column(Integer, default=0, nullable=False)
    processed_jobs_count = Column(Integer, default=0, nullable=False)
    last_heartbeat = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    started_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    stopped_at = Column(DateTime(timezone=True), nullable=True)

    heartbeats = relationship("WorkerHeartbeat", back_populates="worker", cascade="all, delete-orphan")


class WorkerHeartbeat(Base):
    __tablename__ = "worker_heartbeats"
    
    id = Column(Integer, primary_key=True, index=True)
    worker_id = Column(String(255), ForeignKey("workers.id", ondelete="CASCADE"), nullable=False, index=True)
    heartbeat_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    active_jobs_count = Column(Integer, default=0, nullable=False)
    system_metrics = Column(JSON, default=dict, nullable=False)

    worker = relationship("Worker", back_populates="heartbeats")


class ScheduledJob(Base):
    __tablename__ = "scheduled_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    cron_expression = Column(String(100), nullable=False)
    next_run_at = Column(DateTime(timezone=True), nullable=False, index=True)
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class DeadLetterJob(Base):
    __tablename__ = "dead_letter_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    queue_id = Column(Integer, ForeignKey("queues.id", ondelete="CASCADE"), nullable=False, index=True)
    task_type = Column(String(255), nullable=False)
    payload = Column(JSON, default=dict, nullable=False)
    final_error = Column(Text, nullable=False)
    total_attempts = Column(Integer, nullable=False)
    failed_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    worker_id = Column(String(255), nullable=True)
    ai_summary = Column(Text, nullable=True)
    resolution_status = Column(Enum(DLQResolutionStatus), default=DLQResolutionStatus.UNRESOLVED, nullable=False, index=True)

    job = relationship("Job", back_populates="dead_letter_entries")


class JobLog(Base):
    __tablename__ = "job_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    execution_id = Column(Integer, ForeignKey("job_executions.id", ondelete="SET NULL"), nullable=True, index=True)
    log_level = Column(String(50), default="INFO", nullable=False)
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

    job = relationship("Job", back_populates="logs")
