import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.database import get_db
from app.models.schema import Queue, Job, JobExecution, JobLog, JobStatus, JobType, User, UserRole
from app.schemas.schemas import (
    JobCreate, BatchJobCreate, JobResponse, JobExecutionResponse, JobLogResponse
)
from app.core.rbac import get_current_user, require_role

router = APIRouter(prefix="/jobs", tags=["Jobs"])

@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    job_in: JobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MEMBER]))
):
    queue = db.query(Queue).filter(Queue.id == job_in.queue_id).first()
    if not queue:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found")

    # Check idempotency key if present
    if job_in.idempotency_key:
        existing = db.query(Job).filter(
            Job.queue_id == job_in.queue_id,
            Job.idempotency_key == job_in.idempotency_key
        ).first()
        if existing:
            return existing

    now = datetime.now(timezone.utc)
    execute_after = None
    initial_status = JobStatus.QUEUED

    if job_in.job_type == JobType.DELAYED and job_in.delay_seconds:
        execute_after = now + timedelta(seconds=job_in.delay_seconds)
        initial_status = JobStatus.SCHEDULED
    elif job_in.job_type == JobType.SCHEDULED and job_in.scheduled_at:
        execute_after = job_in.scheduled_at
        initial_status = JobStatus.SCHEDULED
    elif job_in.job_type == JobType.RECURRING and job_in.cron_expression:
        initial_status = JobStatus.SCHEDULED

    job = Job(
        queue_id=job_in.queue_id,
        project_id=queue.project_id,
        task_type=job_in.task_type,
        payload=job_in.payload,
        priority=job_in.priority,
        status=initial_status,
        job_type=job_in.job_type,
        execute_after=execute_after,
        cron_expression=job_in.cron_expression,
        idempotency_key=job_in.idempotency_key,
        max_retries=job_in.max_retries if job_in.max_retries is not None else queue.max_retries
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    db.add(JobLog(job_id=job.id, log_level="INFO", message=f"Job created with status '{initial_status.value}'"))
    db.commit()

    return job

@router.post("/batch", response_model=List[JobResponse], status_code=status.HTTP_201_CREATED)
def create_batch_jobs(
    batch_in: BatchJobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MEMBER]))
):
    queue = db.query(Queue).filter(Queue.id == batch_in.queue_id).first()
    if not queue:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found")

    batch_id = f"batch-{uuid.uuid4().hex[:8]}"
    created_jobs = []
    
    for item in batch_in.batch_items:
        j = Job(
            queue_id=batch_in.queue_id,
            project_id=queue.project_id,
            task_type=batch_in.task_type,
            payload=item,
            priority=batch_in.priority,
            status=JobStatus.QUEUED,
            job_type=JobType.BATCH,
            batch_id=batch_id,
            max_retries=queue.max_retries
        )
        db.add(j)
        created_jobs.append(j)

    db.commit()
    for j in created_jobs:
        db.refresh(j)
        db.add(JobLog(job_id=j.id, log_level="INFO", message=f"Batch job {j.id} (Batch ID: {batch_id}) created"))
    db.commit()

    return created_jobs

@router.get("")
def list_jobs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    queue_id: Optional[int] = None,
    project_id: Optional[int] = None,
    status: Optional[JobStatus] = None,
    job_type: Optional[JobType] = None,
    task_type: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Job)
    if queue_id:
        query = query.filter(Job.queue_id == queue_id)
    if project_id:
        query = query.filter(Job.project_id == project_id)
    if status:
        query = query.filter(Job.status == status)
    if job_type:
        query = query.filter(Job.job_type == job_type)
    if task_type:
        query = query.filter(Job.task_type == task_type)
    if search:
        query = query.filter(Job.task_type.ilike(f"%{search}%"))

    total = query.count()
    items = query.order_by(Job.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total > 0 else 1,
        "items": [JobResponse.model_validate(j) for j in items]
    }

@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return job

@router.get("/{job_id}/executions", response_model=List[JobExecutionResponse])
def get_job_executions(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(JobExecution).filter(JobExecution.job_id == job_id).order_by(JobExecution.started_at.asc()).all()

@router.get("/{job_id}/logs", response_model=List[JobLogResponse])
def get_job_logs(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(JobLog).filter(JobLog.job_id == job_id).order_by(JobLog.timestamp.asc()).all()

@router.post("/{job_id}/retry", response_model=JobResponse)
def retry_failed_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MEMBER]))
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    now = datetime.now(timezone.utc)
    job.status = JobStatus.QUEUED
    job.execute_after = None
    job.claimed_by_worker_id = None
    job.updated_at = now
    
    db.add(JobLog(job_id=job.id, log_level="INFO", message="Manual job retry requested via REST API."))
    db.commit()
    db.refresh(job)
    return job
