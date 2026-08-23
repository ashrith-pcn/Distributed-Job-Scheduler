import os
import sys
import time
import logging
from datetime import datetime, timezone, timedelta
from croniter import croniter
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from app.db.database import SessionLocal
from app.models.schema import Job, ScheduledJob, JobLog, JobStatus, JobType
from app.workers.stale_worker_recovery import recover_stale_workers

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s")
logger = logging.getLogger("scheduler.engine")

class SchedulerEngine:
    def __init__(self, poll_interval: float = 2.0):
        self.poll_interval = poll_interval
        self.is_running = False

    def process_scheduled_and_delayed_jobs(self, db: Session) -> int:
        """
        Find SCHEDULED or DELAYED jobs ready for execution (execute_after <= NOW)
        and transition them to QUEUED.
        """
        now = datetime.now(timezone.utc)
        
        due_jobs = db.query(Job).filter(
            Job.status == JobStatus.SCHEDULED,
            Job.execute_after <= now
        ).all()

        queued_count = 0
        for job in due_jobs:
            logger.info(f"[Scheduler] Promoting Scheduled/Delayed Job #{job.id} (Task: '{job.task_type}') -> QUEUED")
            job.status = JobStatus.QUEUED
            job.updated_at = now
            
            db.add(JobLog(
                job_id=job.id,
                log_level="INFO",
                message=f"Job promoted from SCHEDULED to QUEUED by Scheduler Engine at {now.isoformat()}"
            ))

            # If recurring cron job, spawn next scheduled instance
            if job.cron_expression and job.job_type == JobType.RECURRING:
                self._schedule_next_cron_instance(db, job, now)

            queued_count += 1

        if due_jobs:
            db.commit()

        return queued_count

    def _schedule_next_cron_instance(self, db: Session, parent_job: Job, current_time: datetime):
        """Calculate next cron execution date and create next SCHEDULED job instance."""
        try:
            iter = croniter(parent_job.cron_expression, current_time)
            next_run = iter.get_next(datetime)
            if next_run.tzinfo is None:
                next_run = next_run.replace(tzinfo=timezone.utc)

            # Check if next instance already scheduled to avoid duplicate creation
            existing = db.query(Job).filter(
                Job.queue_id == parent_job.queue_id,
                Job.cron_expression == parent_job.cron_expression,
                Job.execute_after == next_run,
                Job.status.in_([JobStatus.SCHEDULED, JobStatus.QUEUED, JobStatus.RUNNING])
            ).first()

            if not existing:
                next_job = Job(
                    queue_id=parent_job.queue_id,
                    project_id=parent_job.project_id,
                    task_type=parent_job.task_type,
                    payload=parent_job.payload,
                    priority=parent_job.priority,
                    status=JobStatus.SCHEDULED,
                    job_type=JobType.RECURRING,
                    execute_after=next_run,
                    cron_expression=parent_job.cron_expression,
                    max_retries=parent_job.max_retries
                )
                db.add(next_job)
                logger.info(f"[Scheduler] Created next recurring cron instance for Job #{parent_job.id} -> Scheduled at {next_run.isoformat()}")
        except Exception as e:
            logger.error(f"Error computing next cron instance for expression '{parent_job.cron_expression}': {e}")

    def run(self):
        """Main scheduler loop."""
        self.is_running = True
        logger.info("Scheduler Engine started. Monitoring delayed, scheduled, cron jobs, and stale workers...")
        
        while self.is_running:
            try:
                with SessionLocal() as db:
                    # 1. Process due scheduled and delayed jobs
                    self.process_scheduled_and_delayed_jobs(db)
                    
                    # 2. Also run stale worker recovery pass
                    recover_stale_workers(db)
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")

            time.sleep(self.poll_interval)

if __name__ == "__main__":
    scheduler = SchedulerEngine()
    scheduler.run()
