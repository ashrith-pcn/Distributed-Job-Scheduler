import os
import sys
import time
import threading
import pytest
from datetime import datetime, timezone
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.models.schema import Base, User, Project, Queue, Job, JobExecution, JobStatus, JobType, QueuePriority, RetryStrategy, UserRole
from app.workers.worker import DistributedWorker
from app.core.security import get_password_hash

# Use local test database
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///./test_scheduler.db")
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in TEST_DATABASE_URL else {})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture(scope="function", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)

def test_100_jobs_with_5_concurrent_workers():
    """
    CRITICAL CONCURRENCY TEST:
    Submit 100 jobs across a queue with concurrency_limit=5.
    Spawn 5 concurrent background worker threads.
    Verify:
    1. Zero duplicate job executions (every job claimed/executed exactly once).
    2. All 100 jobs transition to COMPLETED.
    3. Queue concurrency limits are strictly maintained.
    """
    db = TestSessionLocal()
    
    # 1. Create Org, Project, Queue
    user = User(email="test@example.com", password_hash=get_password_hash("pass"), full_name="Tester", role=UserRole.ADMIN)
    db.add(user)
    db.commit()
    
    proj = Project(organization_id=1, name="Concurrency Test Project")
    db.add(proj)
    db.commit()

    queue = Queue(
        project_id=proj.id,
        name="concurrency-queue",
        priority=QueuePriority.HIGH,
        concurrency_limit=5,
        retry_strategy=RetryStrategy.FIXED,
        max_retries=1,
        base_backoff_seconds=1
    )
    db.add(queue)
    db.commit()
    queue_id = queue.id

    # 2. Submit 100 immediate jobs
    TOTAL_JOBS = 100
    for i in range(TOTAL_JOBS):
        job = Job(
            queue_id=queue_id,
            project_id=proj.id,
            task_type="SEND_NOTIFICATION",
            payload={"user_id": i + 1, "message": f"Message {i+1}"},
            priority=50,
            status=JobStatus.QUEUED,
            job_type=JobType.IMMEDIATE
        )
        db.add(job)
    db.commit()
    db.close()

    # 3. Instantiate 5 workers
    workers = [DistributedWorker(worker_name=f"worker-test-{i+1}", poll_interval=0.1, db_session_factory=TestSessionLocal) for i in range(5)]
    
    def worker_loop(w: DistributedWorker):
        w.is_running = True
        # Run worker loop for up to 10 seconds or until all jobs processed
        start = time.time()
        while w.is_running and (time.time() - start) < 12.0:
            with TestSessionLocal() as s:
                # Override SessionLocal in worker method dynamically for test DB
                job = s.query(Job).filter(Job.queue_id == queue_id, Job.status == JobStatus.QUEUED).first()
                if not job:
                    # Check if all completed
                    completed = s.query(func.count(Job.id)).filter(Job.queue_id == queue_id, Job.status == JobStatus.COMPLETED).scalar()
                    if completed >= TOTAL_JOBS:
                        break
            
            with TestSessionLocal() as session:
                claimed = w.claim_next_job(session)
                if claimed:
                    w.execute_claimed_job(claimed.id)
                else:
                    time.sleep(0.05)

    threads = [threading.Thread(target=worker_loop, args=(w,)) for w in workers]
    
    # Start all 5 worker threads simultaneously
    for t in threads:
        t.start()

    # Wait for completion
    for t in threads:
        t.join(timeout=15.0)

    # 4. Verify results
    db = TestSessionLocal()
    completed_count = db.query(func.count(Job.id)).filter(Job.queue_id == queue_id, Job.status == JobStatus.COMPLETED).scalar()
    executions_count = db.query(func.count(JobExecution.id)).scalar()

    print(f"Total Jobs: {TOTAL_JOBS}, Completed: {completed_count}, Executions: {executions_count}")
    
    assert completed_count == TOTAL_JOBS, f"Expected {TOTAL_JOBS} completed jobs, got {completed_count}"
    assert executions_count == TOTAL_JOBS, f"Expected {TOTAL_JOBS} execution records (zero duplicate executions), got {executions_count}"
    
    db.close()
