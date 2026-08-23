from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.schema import DeadLetterJob, Job, JobLog, JobStatus, DLQResolutionStatus, User, UserRole
from app.schemas.schemas import DeadLetterJobResponse, JobResponse
from app.services.ai_summary import generate_failure_summary
from app.core.rbac import get_current_user, require_role

router = APIRouter(prefix="/dlq", tags=["Dead Letter Queue"])

@router.get("", response_model=List[DeadLetterJobResponse])
def list_dlq_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(DeadLetterJob).order_by(DeadLetterJob.failed_at.desc()).all()

@router.post("/{dlq_id}/retry", response_model=JobResponse)
def retry_dlq_job(
    dlq_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MEMBER]))
):
    dlq_entry = db.query(DeadLetterJob).filter(DeadLetterJob.id == dlq_id).first()
    if not dlq_entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DLQ entry not found")

    job = db.query(Job).filter(Job.id == dlq_entry.job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated Job not found")

    now = datetime.now(timezone.utc)
    job.status = JobStatus.QUEUED
    job.attempts = 0 # Reset attempt counter for clean retry cycle
    job.execute_after = None
    job.claimed_by_worker_id = None
    job.updated_at = now

    dlq_entry.resolution_status = DLQResolutionStatus.RETRIED

    db.add(JobLog(job_id=job.id, log_level="INFO", message=f"Job re-queued from Dead Letter Queue (DLQ Entry #{dlq_id})."))
    db.commit()
    db.refresh(job)
    return job

@router.post("/{dlq_id}/generate-summary", response_model=DeadLetterJobResponse)
def trigger_ai_summary(
    dlq_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    dlq_entry = db.query(DeadLetterJob).filter(DeadLetterJob.id == dlq_id).first()
    if not dlq_entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DLQ entry not found")

    summary = generate_failure_summary(
        task_type=dlq_entry.task_type,
        final_error=dlq_entry.final_error,
        total_attempts=dlq_entry.total_attempts,
        payload=dlq_entry.payload,
        worker_id=dlq_entry.worker_id
    )

    dlq_entry.ai_summary = summary
    db.commit()
    db.refresh(dlq_entry)
    return dlq_entry
