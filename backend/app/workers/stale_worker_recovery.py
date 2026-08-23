import os
import sys
import time
import logging
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from app.core.config import settings
from app.db.database import SessionLocal
from app.models.schema import Worker, Job, JobLog, WorkerStatus, JobStatus

logger = logging.getLogger("scheduler.stale_worker_recovery")

def recover_stale_workers(db: Session) -> int:
    """
    Detect workers that missed heartbeats (> threshold seconds),
    mark them STALE, and re-queue any orphaned jobs they claimed.
    """
    now = datetime.now(timezone.utc)
    stale_cutoff = now - timedelta(seconds=settings.STALE_WORKER_THRESHOLD_SECONDS)
    
    stale_workers = db.query(Worker).filter(
        Worker.status == WorkerStatus.ACTIVE,
        Worker.last_heartbeat < stale_cutoff
    ).all()

    recovered_jobs_count = 0

    for worker in stale_workers:
        logger.warning(f"Worker '{worker.id}' missed heartbeats since {worker.last_heartbeat}. Marking STALE...")
        worker.status = WorkerStatus.STALE
        
        # Find orphaned jobs claimed by this stale worker
        orphaned_jobs = db.query(Job).filter(
            Job.claimed_by_worker_id == worker.id,
            Job.status.in_([JobStatus.CLAIMED, JobStatus.RUNNING])
        ).all()

        for job in orphaned_jobs:
            logger.warning(f"Re-queueing orphaned Job #{job.id} previously claimed by stale worker '{worker.id}'")
            job.status = JobStatus.QUEUED
            job.claimed_by_worker_id = None
            job.updated_at = now
            
            db.add(JobLog(
                job_id=job.id,
                log_level="WARNING",
                message=f"Job automatically re-queued after worker '{worker.id}' was declared STALE (missed heartbeats)."
            ))
            recovered_jobs_count += 1

    if stale_workers or recovered_jobs_count > 0:
        db.commit()

    return recovered_jobs_count

def run_stale_recovery_loop(interval_seconds: float = 10.0):
    """Background monitor thread loop for stale worker recovery."""
    logger.info("Starting Stale Worker Recovery monitor loop...")
    while True:
        try:
            with SessionLocal() as db:
                recover_stale_workers(db)
        except Exception as e:
            logger.error(f"Error in stale worker recovery loop: {e}")
        time.sleep(interval_seconds)

if __name__ == "__main__":
    run_stale_recovery_loop()
