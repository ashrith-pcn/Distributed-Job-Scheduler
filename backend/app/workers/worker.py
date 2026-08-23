import os
import sys
import time
import signal
import socket
import logging
import threading
from datetime import datetime, timezone, timedelta
from typing import Optional, List
from sqlalchemy import create_engine, select, func, text, and_, or_
from sqlalchemy.orm import sessionmaker, Session

# Ensure backend root is in sys.path when running worker as script
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from app.core.config import settings
from app.db.database import engine, SessionLocal
from app.models.schema import (
    Job, Queue, JobExecution, Worker, WorkerHeartbeat, DeadLetterJob, JobLog,
    JobStatus, WorkerStatus, RetryStrategy, DLQResolutionStatus
)
from app.tasks.registry import execute_task, TaskExecutionError
from app.services.ai_summary import generate_failure_summary

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s")
logger = logging.getLogger("scheduler.worker")

_sqlite_claim_lock = threading.Lock()

class DistributedWorker:
    def __init__(self, worker_name: Optional[str] = None, poll_interval: float = 1.0, db_session_factory=None):
        hostname = socket.gethostname()
        pid = os.getpid()
        self.worker_id = worker_name or f"worker-{hostname}-{pid}"
        self.worker_name = worker_name or f"Worker-{pid}"
        self.hostname = hostname
        self.pid = pid
        self.poll_interval = poll_interval
        self.is_running = False
        self.active_jobs = 0
        self.processed_jobs = 0
        self.active_threads: List[threading.Thread] = []
        self._lock = threading.Lock()
        self.SessionLocal = db_session_factory or SessionLocal

    def register_worker(self, db: Session):
        """Register worker instance in database upon startup."""
        existing = db.query(Worker).filter(Worker.id == self.worker_id).first()
        now = datetime.now(timezone.utc)
        if existing:
            existing.status = WorkerStatus.ACTIVE
            existing.last_heartbeat = now
            existing.started_at = now
            existing.stopped_at = None
        else:
            w = Worker(
                id=self.worker_id,
                worker_name=self.worker_name,
                status=WorkerStatus.ACTIVE,
                hostname=self.hostname,
                pid=self.pid,
                active_jobs_count=0,
                processed_jobs_count=0,
                last_heartbeat=now,
                started_at=now
            )
            db.add(w)
        db.commit()
        logger.info(f"Worker '{self.worker_id}' registered successfully.")

    def send_heartbeat(self):
        """Background thread loop to send periodic worker heartbeats."""
        while self.is_running:
            try:
                with self.SessionLocal() as db:
                    w = db.query(Worker).filter(Worker.id == self.worker_id).first()
                    now = datetime.now(timezone.utc)
                    if w:
                        w.last_heartbeat = now
                        with self._lock:
                            w.active_jobs_count = self.active_jobs
                            w.processed_jobs_count = self.processed_jobs
                        w.status = WorkerStatus.ACTIVE
                    
                    hb = WorkerHeartbeat(
                        worker_id=self.worker_id,
                        heartbeat_at=now,
                        active_jobs_count=self.active_jobs,
                        system_metrics={"pid": self.pid, "active_threads": threading.active_count()}
                    )
                    db.add(hb)
                    db.commit()
            except Exception as e:
                logger.error(f"Error sending heartbeat for worker '{self.worker_id}': {e}")
            time.sleep(settings.HEARTBEAT_INTERVAL_SECONDS)

    def claim_next_job(self, db: Session) -> Optional[Job]:
        """
        ATOMIC JOB CLAIMING WITH TRANSACTIONAL CONCURRENCY CONTROL:
        1. Fetch all active, non-paused queues.
        2. Derive current RUNNING count per queue transactionally.
        3. If active < queue.concurrency_limit, claim highest-priority candidate job
           using SELECT ... FOR UPDATE SKIP LOCKED.
        """
        now = datetime.now(timezone.utc)
        
        acquired = False
        is_sqlite = db.bind.dialect.name == "sqlite"
        if is_sqlite:
            _sqlite_claim_lock.acquire()
            acquired = True

        try:
            active_queues = db.query(Queue).filter(Queue.is_paused == False).all()
            if not active_queues:
                return None

            for q_summary in active_queues:
                # Lock Queue row first to serialize queue concurrency decision across competing workers
                queue_query = db.query(Queue).filter(Queue.id == q_summary.id)
                if not is_sqlite:
                    queue_query = queue_query.with_for_update()
                
                queue = queue_query.first()
                if not queue or queue.is_paused:
                    continue

                running_count = db.query(func.count(Job.id)).filter(
                    Job.queue_id == queue.id,
                    Job.status == JobStatus.RUNNING
                ).scalar() or 0

                if running_count >= queue.concurrency_limit:
                    continue

                query = db.query(Job).filter(
                    Job.queue_id == queue.id,
                    Job.status == JobStatus.QUEUED,
                    or_(Job.execute_after == None, Job.execute_after <= now)
                ).order_by(Job.priority.desc(), Job.created_at.asc())

                if not is_sqlite:
                    query = query.with_for_update(skip_locked=True)

                candidate_job = query.first()
                if candidate_job:
                    candidate_job.status = JobStatus.RUNNING
                    candidate_job.claimed_by_worker_id = self.worker_id
                    candidate_job.updated_at = now

                    execution = JobExecution(
                        job_id=candidate_job.id,
                        worker_id=self.worker_id,
                        status=JobStatus.RUNNING,
                        attempt_number=candidate_job.attempts + 1,
                        started_at=now
                    )
                    db.add(execution)
                    db.commit()
                    db.refresh(candidate_job)
                    logger.info(f"Worker '{self.worker_id}' claimed Job #{candidate_job.id} (Queue: '{queue.name}', Task: '{candidate_job.task_type}')")
                    return candidate_job

            return None
        finally:
            if acquired:
                _sqlite_claim_lock.release()

    def execute_claimed_job(self, job_id: int):
        """Execute task handler in worker thread and handle completion/retry/DLQ."""
        with self._lock:
            self.active_jobs += 1

        try:
            with self.SessionLocal() as db:
                job = db.query(Job).filter(Job.id == job_id).first()
                if not job:
                    return

                queue = db.query(Queue).filter(Queue.id == job.queue_id).first()
                retry_strategy = queue.retry_strategy if queue else RetryStrategy.EXPONENTIAL
                base_backoff = queue.base_backoff_seconds if queue else 5

                current_attempt = job.attempts + 1
                start_time = datetime.now(timezone.utc)
                
                # Execute registered task
                try:
                    logger.info(f"Executing Job #{job.id} [Attempt {current_attempt}/{job.max_retries}]...")
                    result = execute_task(job.task_type, job.payload)
                    
                    # SUCCESS
                    now = datetime.now(timezone.utc)
                    job.status = JobStatus.COMPLETED
                    job.attempts = current_attempt
                    job.updated_at = now
                    
                    # Update execution record
                    exec_record = db.query(JobExecution).filter(
                        JobExecution.job_id == job.id,
                        JobExecution.worker_id == self.worker_id,
                        JobExecution.attempt_number == current_attempt
                    ).first()
                    if exec_record:
                        exec_record.status = JobStatus.COMPLETED
                        exec_record.finished_at = now
                        exec_record.execution_logs = [{"timestamp": now.isoformat(), "result": result}]

                    # Log entry
                    db.add(JobLog(job_id=job.id, execution_id=exec_record.id if exec_record else None, log_level="INFO", message=f"Job completed successfully: {result}"))
                    db.commit()
                    
                    with self._lock:
                        self.processed_jobs += 1
                    logger.info(f"Job #{job.id} COMPLETED successfully.")

                except Exception as err:
                    # FAILURE
                    now = datetime.now(timezone.utc)
                    error_msg = str(err)
                    job.attempts = current_attempt
                    job.last_error = error_msg
                    job.updated_at = now

                    exec_record = db.query(JobExecution).filter(
                        JobExecution.job_id == job.id,
                        JobExecution.worker_id == self.worker_id,
                        JobExecution.attempt_number == current_attempt
                    ).first()
                    if exec_record:
                        exec_record.status = JobStatus.FAILED
                        exec_record.finished_at = now
                        exec_record.error_message = error_msg

                    # Determine Retry vs DLQ
                    if current_attempt < job.max_retries:
                        # RETRY WITH BACKOFF
                        if retry_strategy == RetryStrategy.FIXED:
                            delay_sec = base_backoff
                        elif retry_strategy == RetryStrategy.LINEAR:
                            delay_sec = base_backoff * current_attempt
                        else: # EXPONENTIAL
                            delay_sec = base_backoff * (2 ** (current_attempt - 1))

                        execute_after = now + timedelta(seconds=delay_sec)
                        job.status = JobStatus.QUEUED
                        job.execute_after = execute_after

                        log_msg = f"Job failed (Attempt {current_attempt}/{job.max_retries}): {error_msg}. Retrying in {delay_sec}s using {retry_strategy.value} backoff."
                        db.add(JobLog(job_id=job.id, execution_id=exec_record.id if exec_record else None, log_level="WARNING", message=log_msg))
                        logger.warning(f"Job #{job.id} FAILED. {log_msg}")

                    else:
                        # MOVE TO DEAD LETTER QUEUE (DLQ)
                        job.status = JobStatus.DEAD_LETTER
                        
                        # Generate AI / Heuristic failure summary
                        ai_summary = generate_failure_summary(
                            task_type=job.task_type,
                            final_error=error_msg,
                            total_attempts=current_attempt,
                            payload=job.payload,
                            worker_id=self.worker_id
                        )

                        dlq_entry = DeadLetterJob(
                            job_id=job.id,
                            queue_id=job.queue_id,
                            task_type=job.task_type,
                            payload=job.payload,
                            final_error=error_msg,
                            total_attempts=current_attempt,
                            failed_at=now,
                            worker_id=self.worker_id,
                            ai_summary=ai_summary,
                            resolution_status=DLQResolutionStatus.UNRESOLVED
                        )
                        db.add(dlq_entry)

                        log_msg = f"Job exhausted max retries ({job.max_retries}). Moved to Dead Letter Queue (DLQ)."
                        db.add(JobLog(job_id=job.id, execution_id=exec_record.id if exec_record else None, log_level="ERROR", message=log_msg))
                        logger.error(f"Job #{job.id} MOVED TO DLQ. {log_msg}")

                    db.commit()

        finally:
            with self._lock:
                self.active_jobs -= 1

    def run(self):
        """Main worker loop."""
        self.is_running = True
        
        # Setup signal handlers for Graceful Shutdown
        def signal_handler(signum, frame):
            logger.info(f"Worker '{self.worker_id}' received shutdown signal ({signum}). Initiating graceful shutdown...")
            self.shutdown()

        try:
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
        except (ValueError, AttributeError):
            # Signal handling inside subthreads on Windows
            pass

        with self.SessionLocal() as db:
            self.register_worker(db)

        # Start heartbeat thread
        hb_thread = threading.Thread(target=self.send_heartbeat, daemon=True)
        hb_thread.start()

        logger.info(f"Worker '{self.worker_id}' is active and polling queues...")
        
        while self.is_running:
            try:
                with self.SessionLocal() as db:
                    job = self.claim_next_job(db)
                    if job:
                        # Spawn thread for concurrent execution
                        t = threading.Thread(target=self.execute_claimed_job, args=(job.id,))
                        t.start()
                        self.active_threads.append(t)
                        # Clean up finished threads
                        self.active_threads = [th for th in self.active_threads if th.is_alive()]
                    else:
                        time.sleep(self.poll_interval)
            except Exception as e:
                logger.error(f"Worker poll error: {e}")
                time.sleep(self.poll_interval)

        self.shutdown()

    def shutdown(self):
        """Graceful Shutdown procedure."""
        if not self.is_running:
            return
        self.is_running = False
        logger.info(f"Worker '{self.worker_id}' stopping. Waiting for active jobs to complete ({len(self.active_threads)} threads)...")
        
        for t in self.active_threads:
            if t.is_alive():
                t.join(timeout=10.0)

        # Mark status SHUTDOWN in DB
        try:
            with self.SessionLocal() as db:
                w = db.query(Worker).filter(Worker.id == self.worker_id).first()
                if w:
                    w.status = WorkerStatus.SHUTDOWN
                    w.stopped_at = datetime.now(timezone.utc)
                    db.commit()
            logger.info(f"Worker '{self.worker_id}' shutdown completed cleanly.")
        except Exception as e:
            logger.error(f"Error marking worker shutdown in DB: {e}")

if __name__ == "__main__":
    worker_name = sys.argv[1] if len(sys.argv) > 1 else None
    worker = DistributedWorker(worker_name=worker_name)
    worker.run()
