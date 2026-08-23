import os
import sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.db.database import get_db
from app.models.schema import Base

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///./test_scheduler_api.db")
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in TEST_DATABASE_URL else {})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

def override_get_db():
    try:
        db = TestSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_api_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)

def test_full_api_workflow_auth_queues_jobs_rbac():
    # 1. Register Admin User
    res = client.post("/api/v1/auth/register", json={
        "email": "api_admin@example.com",
        "password": "password123",
        "full_name": "API Admin",
        "role": "ADMIN"
    })
    assert res.status_code == 201
    data = res.json()
    token = data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Register Viewer User (for RBAC test)
    res_viewer = client.post("/api/v1/auth/register", json={
        "email": "viewer@example.com",
        "password": "password123",
        "full_name": "Read Only Viewer",
        "role": "VIEWER"
    })
    assert res_viewer.status_code == 201
    viewer_token = res_viewer.json()["access_token"]
    viewer_headers = {"Authorization": f"Bearer {viewer_token}"}

    # 3. Create Project
    res_proj = client.post("/api/v1/projects", json={"name": "API Test Project"}, headers=headers)
    assert res_proj.status_code == 201
    project_id = res_proj.json()["id"]

    # 4. Create Queue (Admin)
    res_queue = client.post("/api/v1/queues", json={
        "project_id": project_id,
        "name": "api-queue",
        "priority": "HIGH",
        "concurrency_limit": 3
    }, headers=headers)
    assert res_queue.status_code == 201
    queue_id = res_queue.json()["id"]

    # 5. RBAC Check: Viewer trying to pause queue should get 403 FORBIDDEN
    res_forbidden = client.post(f"/api/v1/queues/{queue_id}/pause", headers=viewer_headers)
    assert res_forbidden.status_code == 403

    # 6. Admin pausing queue -> 200 OK
    res_pause = client.post(f"/api/v1/queues/{queue_id}/pause", headers=headers)
    assert res_pause.status_code == 200
    assert res_pause.json()["is_paused"] is True

    # Resume queue
    client.post(f"/api/v1/queues/{queue_id}/resume", headers=headers)

    # 7. Create Job
    res_job = client.post("/api/v1/jobs", json={
        "queue_id": queue_id,
        "task_type": "SEND_EMAIL",
        "payload": {"to": "api_test@example.com"},
        "priority": 70
    }, headers=headers)
    assert res_job.status_code == 201
    job_id = res_job.json()["id"]

    # 8. List Jobs
    res_list = client.get(f"/api/v1/jobs?queue_id={queue_id}", headers=headers)
    assert res_list.status_code == 200
    assert res_list.json()["total"] == 1

    # 9. Get Metrics
    res_metrics = client.get("/api/v1/metrics", headers=headers)
    assert res_metrics.status_code == 200
    assert res_metrics.json()["total_jobs"] >= 1
