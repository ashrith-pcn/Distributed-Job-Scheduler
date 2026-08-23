from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.database import get_db
from app.models.schema import Job, Queue, Worker, DeadLetterJob, JobStatus, WorkerStatus, User
from app.schemas.schemas import MetricsResponse
from app.core.rbac import get_current_user

router = APIRouter(prefix="/metrics", tags=["Metrics & System Observability"])

@router.get("", response_model=MetricsResponse)
def get_system_metrics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    total_jobs = db.query(func.count(Job.id)).scalar() or 0
    queued_jobs = db.query(func.count(Job.id)).filter(Job.status == JobStatus.QUEUED).scalar() or 0
    running_jobs = db.query(func.count(Job.id)).filter(Job.status == JobStatus.RUNNING).scalar() or 0
    completed_jobs = db.query(func.count(Job.id)).filter(Job.status == JobStatus.COMPLETED).scalar() or 0
    failed_jobs = db.query(func.count(Job.id)).filter(Job.status == JobStatus.FAILED).scalar() or 0
    dead_letter_jobs = db.query(func.count(Job.id)).filter(Job.status == JobStatus.DEAD_LETTER).scalar() or 0

    active_workers = db.query(func.count(Worker.id)).filter(Worker.status == WorkerStatus.ACTIVE).scalar() or 0
    stale_workers = db.query(func.count(Worker.id)).filter(Worker.status == WorkerStatus.STALE).scalar() or 0
    total_queues = db.query(func.count(Queue.id)).scalar() or 0

    # Calculate throughput (jobs completed in last 5 minutes / 5)
    now = datetime.now(timezone.utc)
    five_mins_ago = now - timedelta(minutes=5)
    recent_completed = db.query(func.count(Job.id)).filter(
        Job.status == JobStatus.COMPLETED,
        Job.updated_at >= five_mins_ago
    ).scalar() or 0
    throughput = round(recent_completed / 5.0, 2)

    total_finished = completed_jobs + failed_jobs + dead_letter_jobs
    success_rate = round((completed_jobs / total_finished * 100.0), 1) if total_finished > 0 else 100.0

    return MetricsResponse(
        total_jobs=total_jobs,
        queued_jobs=queued_jobs,
        running_jobs=running_jobs,
        completed_jobs=completed_jobs,
        failed_jobs=failed_jobs,
        dead_letter_jobs=dead_letter_jobs,
        active_workers=active_workers,
        stale_workers=stale_workers,
        total_queues=total_queues,
        throughput_per_minute=throughput,
        success_rate_percentage=success_rate
    )
