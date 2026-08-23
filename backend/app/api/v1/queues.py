from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from app.db.database import get_db
from app.models.schema import Queue, Project, Job, JobStatus, User, UserRole
from app.schemas.schemas import QueueCreate, QueueUpdate, QueueResponse
from app.core.rbac import get_current_user, require_role

router = APIRouter(prefix="/queues", tags=["Queues"])

def _populate_queue_stats(db: Session, queue: Queue) -> QueueResponse:
    active_cnt = db.query(func.count(Job.id)).filter(Job.queue_id == queue.id, Job.status == JobStatus.RUNNING).scalar() or 0
    queued_cnt = db.query(func.count(Job.id)).filter(Job.queue_id == queue.id, Job.status.in_([JobStatus.QUEUED, JobStatus.SCHEDULED])).scalar() or 0
    completed_cnt = db.query(func.count(Job.id)).filter(Job.queue_id == queue.id, Job.status == JobStatus.COMPLETED).scalar() or 0
    failed_cnt = db.query(func.count(Job.id)).filter(Job.queue_id == queue.id, Job.status.in_([JobStatus.FAILED, JobStatus.DEAD_LETTER])).scalar() or 0

    res = QueueResponse.model_validate(queue)
    res.active_jobs_count = active_cnt
    res.queued_jobs_count = queued_cnt
    res.completed_jobs_count = completed_cnt
    res.failed_jobs_count = failed_cnt
    return res

@router.post("", response_model=QueueResponse, status_code=status.HTTP_201_CREATED)
def create_queue(
    queue_in: QueueCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MEMBER]))
):
    project = db.query(Project).filter(Project.id == queue_in.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    existing = db.query(Queue).filter(Queue.project_id == queue_in.project_id, Queue.name == queue_in.name).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Queue with this name already exists in project.")

    queue = Queue(
        project_id=queue_in.project_id,
        name=queue_in.name,
        priority=queue_in.priority,
        concurrency_limit=queue_in.concurrency_limit,
        retry_strategy=queue_in.retry_strategy,
        max_retries=queue_in.max_retries,
        base_backoff_seconds=queue_in.base_backoff_seconds
    )
    db.add(queue)
    db.commit()
    db.refresh(queue)
    return _populate_queue_stats(db, queue)

@router.get("", response_model=List[QueueResponse])
def list_queues(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Queue)
    if project_id:
        query = query.filter(Queue.project_id == project_id)
    queues = query.order_by(Queue.created_at.desc()).all()
    return [_populate_queue_stats(db, q) for q in queues]

@router.get("/{queue_id}", response_model=QueueResponse)
def get_queue(
    queue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    queue = db.query(Queue).filter(Queue.id == queue_id).first()
    if not queue:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found")
    return _populate_queue_stats(db, queue)

@router.patch("/{queue_id}", response_model=QueueResponse)
def update_queue(
    queue_id: int,
    update_in: QueueUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MEMBER]))
):
    queue = db.query(Queue).filter(Queue.id == queue_id).first()
    if not queue:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found")

    if update_in.priority is not None:
        queue.priority = update_in.priority
    if update_in.concurrency_limit is not None:
        queue.concurrency_limit = update_in.concurrency_limit
    if update_in.retry_strategy is not None:
        queue.retry_strategy = update_in.retry_strategy
    if update_in.max_retries is not None:
        queue.max_retries = update_in.max_retries
    if update_in.base_backoff_seconds is not None:
        queue.base_backoff_seconds = update_in.base_backoff_seconds
    if update_in.is_paused is not None:
        queue.is_paused = update_in.is_paused

    db.commit()
    db.refresh(queue)
    return _populate_queue_stats(db, queue)

@router.post("/{queue_id}/pause", response_model=QueueResponse)
def pause_queue(
    queue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MEMBER]))
):
    queue = db.query(Queue).filter(Queue.id == queue_id).first()
    if not queue:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found")
    queue.is_paused = True
    db.commit()
    db.refresh(queue)
    return _populate_queue_stats(db, queue)

@router.post("/{queue_id}/resume", response_model=QueueResponse)
def resume_queue(
    queue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MEMBER]))
):
    queue = db.query(Queue).filter(Queue.id == queue_id).first()
    if not queue:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found")
    queue.is_paused = False
    db.commit()
    db.refresh(queue)
    return _populate_queue_stats(db, queue)
