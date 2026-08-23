import os
import sys
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.models.schema import Base, User, Project, Queue, Job, DeadLetterJob, JobStatus, JobType, QueuePriority, RetryStrategy, UserRole, DLQResolutionStatus
from app.workers.worker import DistributedWorker
from app.core.security import get_password_hash

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///./test_scheduler_rel.db")
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in TEST_DATABASE_URL else {})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture(scope="function", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)

def test_retry_policy_and_dead_letter_queue_transition():
    """
    RELIABILITY TEST:
    1. Submit SIMULATE_FAILURE task with max_retries = 3.
    2. Execute job across 3 attempts.
    3. Verify that attempt 1 & 2 fail and trigger retry with backoff.
    4. Verify that attempt 3 exhausts retries and transitions job to DEAD_LETTER status.
    5. Verify creation of DeadLetterJob entry with AI / heuristic diagnostic summary.
    """
    db = TestSessionLocal()

    user = User(email="test@example.com", password_hash=get_password_hash("pass"), full_name="Tester", role=UserRole.ADMIN)
    db.add(user)
    db.commit()
    
    proj = Project(organization_id=1, name="Reliability Project")
    db.add(proj)
    db.commit()

    queue = Queue(
        project_id=proj.id,
        name="reliability-queue",
        priority=QueuePriority.HIGH,
        concurrency_limit=5,
        retry_strategy=RetryStrategy.EXPONENTIAL,
        max_retries=3,
        base_backoff_seconds=1
    )
    db.add(queue)
    db.commit()

    failing_job = Job(
        queue_id=queue.id,
        project_id=proj.id,
        task_type="SIMULATE_FAILURE",
        payload={"error_message": "Database connection timeout during transaction"},
        priority=50,
        status=JobStatus.QUEUED,
        job_type=JobType.IMMEDIATE,
        max_retries=3
    )
    db.add(failing_job)
    db.commit()
    job_id = failing_job.id
    db.close()

    worker = DistributedWorker(worker_name="test-worker-dlq", poll_interval=0.1, db_session_factory=TestSessionLocal)

    # Attempt 1
    with TestSessionLocal() as s:
        claimed = worker.claim_next_job(s)
        assert claimed is not None
        worker.execute_claimed_job(claimed.id)

    with TestSessionLocal() as s:
        j = s.query(Job).filter(Job.id == job_id).first()
        assert j.attempts == 1
        assert j.status == JobStatus.QUEUED # Re-queued for attempt 2
        # Reset execute_after so attempt 2 is immediately eligible in test step
        j.execute_after = None
        s.commit()

    # Attempt 2
    with TestSessionLocal() as s:
        claimed = worker.claim_next_job(s)
        assert claimed is not None
        worker.execute_claimed_job(claimed.id)

    with TestSessionLocal() as s:
        j = s.query(Job).filter(Job.id == job_id).first()
        assert j.attempts == 2
        assert j.status == JobStatus.QUEUED # Re-queued for attempt 3
        j.execute_after = None
        s.commit()

    # Attempt 3 (Final attempt -> DLQ)
    with TestSessionLocal() as s:
        claimed = worker.claim_next_job(s)
        assert claimed is not None
        worker.execute_claimed_job(claimed.id)

    # Verify DLQ Transition
    with TestSessionLocal() as s:
        j = s.query(Job).filter(Job.id == job_id).first()
        assert j.attempts == 3
        assert j.status == JobStatus.DEAD_LETTER

        dlq_entry = s.query(DeadLetterJob).filter(DeadLetterJob.job_id == job_id).first()
        assert dlq_entry is not None
        assert dlq_entry.total_attempts == 3
        assert "timeout" in dlq_entry.final_error.lower()
        assert dlq_entry.ai_summary is not None
        assert dlq_entry.resolution_status == DLQResolutionStatus.UNRESOLVED
        print("DLQ AI Summary:\n", dlq_entry.ai_summary)
