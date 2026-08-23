from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from app.db.database import get_db
from app.models.schema import (
    User, Organization, OrganizationMember, Project, Queue, Job, UserRole,
    QueuePriority, RetryStrategy, JobStatus, JobType
)
from app.core.security import get_password_hash
from app.api.v1 import auth, projects, queues, jobs, workers, dlq, metrics

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(queues.router)
api_router.include_router(jobs.router)
api_router.include_router(workers.router)
api_router.include_router(dlq.router)
api_router.include_router(metrics.router)

@api_router.post("/seed-demo-data", status_code=status.HTTP_201_CREATED)
def seed_demo_data(db: Session = Depends(get_db)):
    """Seed comprehensive demo data for instant dashboard demonstration."""
    # 1. Demo User
    admin = db.query(User).filter(User.email == "admin@codity.ai").first()
    if not admin:
        admin = User(
            email="admin@codity.ai",
            password_hash=get_password_hash("admin123"),
            full_name="System Admin",
            role=UserRole.ADMIN
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)

    # 2. Demo Organization & Project
    org = db.query(Organization).first()
    if not org:
        org = Organization(name="Demo Organization")
        db.add(org)
        db.commit()
        db.refresh(org)
        db.add(OrganizationMember(user_id=admin.id, organization_id=org.id, role=UserRole.ADMIN))
        db.commit()

    proj = db.query(Project).filter(Project.organization_id == org.id).first()
    if not proj:
        proj = Project(organization_id=org.id, name="E-Commerce Platform", description="Core e-commerce background job pipeline")
        db.add(proj)
        db.commit()
        db.refresh(proj)

    # 3. Demo Queues
    q_email = db.query(Queue).filter(Queue.project_id == proj.id, Queue.name == "email-processing").first()
    if not q_email:
        q_email = Queue(project_id=proj.id, name="email-processing", priority=QueuePriority.HIGH, concurrency_limit=5, retry_strategy=RetryStrategy.EXPONENTIAL, max_retries=3, base_backoff_seconds=5)
        db.add(q_email)

    q_report = db.query(Queue).filter(Queue.project_id == proj.id, Queue.name == "report-generation").first()
    if not q_report:
        q_report = Queue(project_id=proj.id, name="report-generation", priority=QueuePriority.MEDIUM, concurrency_limit=2, retry_strategy=RetryStrategy.LINEAR, max_retries=3, base_backoff_seconds=10)
        db.add(q_report)

    q_notif = db.query(Queue).filter(Queue.project_id == proj.id, Queue.name == "notifications").first()
    if not q_notif:
        q_notif = Queue(project_id=proj.id, name="notifications", priority=QueuePriority.CRITICAL, concurrency_limit=10, retry_strategy=RetryStrategy.FIXED, max_retries=2, base_backoff_seconds=3)
        db.add(q_notif)

    db.commit()
    db.refresh(q_email)
    db.refresh(q_report)
    db.refresh(q_notif)

    # 4. Seed Jobs
    jobs_to_create = [
        # Immediate jobs
        Job(queue_id=q_email.id, project_id=proj.id, task_type="SEND_EMAIL", payload={"to": "customer1@example.com", "subject": "Order Confirmation #1001"}, priority=80, status=JobStatus.QUEUED, job_type=JobType.IMMEDIATE),
        Job(queue_id=q_email.id, project_id=proj.id, task_type="SEND_EMAIL", payload={"to": "customer2@example.com", "subject": "Welcome to Platform"}, priority=60, status=JobStatus.QUEUED, job_type=JobType.IMMEDIATE),
        Job(queue_id=q_report.id, project_id=proj.id, task_type="GENERATE_REPORT", payload={"report_id": 402, "format": "PDF"}, priority=50, status=JobStatus.QUEUED, job_type=JobType.IMMEDIATE),
        
        # Delayed & Scheduled
        Job(queue_id=q_notif.id, project_id=proj.id, task_type="SEND_NOTIFICATION", payload={"user_id": 88, "message": "Your report is ready"}, priority=90, status=JobStatus.SCHEDULED, job_type=JobType.DELAYED, execute_after=datetime.now(timezone.utc) + timedelta(minutes=2)),
        
        # Recurring Cron Job
        Job(queue_id=q_report.id, project_id=proj.id, task_type="PROCESS_DATA", payload={"records_count": 1000}, priority=40, status=JobStatus.SCHEDULED, job_type=JobType.RECURRING, cron_expression="*/5 * * * *", execute_after=datetime.now(timezone.utc) + timedelta(minutes=5)),
        
        # Intentional Failure for Retry & DLQ demo
        Job(queue_id=q_email.id, project_id=proj.id, task_type="SIMULATE_FAILURE", payload={"error_message": "SMTP Connection refused on mail-gateway-01"}, priority=100, status=JobStatus.QUEUED, job_type=JobType.IMMEDIATE, max_retries=3)
    ]

    for j in jobs_to_create:
        db.add(j)
    db.commit()

    return {"message": "Demo data successfully seeded!", "user": admin.email, "project": proj.name, "queues": 3, "jobs_created": len(jobs_to_create)}
