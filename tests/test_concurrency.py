import uuid

import pytest
from sqlalchemy import delete, select

from app.database import SessionLocal
from app.models.job import Job
from app.models.tenant import Tenant

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient
from sqlalchemy import func

from app.main import app

from app.models.job import Job, JobStatus
from app.workers.job_worker import process_job

@pytest.fixture
def test_tenant():
    db = SessionLocal()
    tenant_id = None

    try:
        database = db.get_bind().url.database or ""
        if "test" not in database:
            pytest.fail(f"Refusing to run against database '{database}'")

        api_key = f"test-{uuid.uuid4()}"
        tenant = Tenant(name="Pytest Tenant", api_key=api_key, credits=1)
        db.add(tenant)
        db.commit()
        tenant_id = tenant.id

        yield tenant_id, api_key

    finally:
        try:
            if tenant_id is not None:
                db.rollback()
                db.execute(
                    select(Tenant.id).where(Tenant.id == tenant_id).with_for_update()
                )
                db.execute(delete(Job).where(Job.tenant_id == tenant_id))
                db.execute(delete(Tenant).where(Tenant.id == tenant_id))
                db.commit()
        finally:
            db.close()

def test_concurrent_job_creation(test_tenant, monkeypatch):
    tenant_id, api_key = test_tenant

    monkeypatch.setattr("app.workers.job_worker.random.random", lambda: 0.9)

    with TestClient(app) as client:
        barrier = Barrier(5)

        def send_request(_):
            barrier.wait(timeout=10)
            response = client.post(
                "/jobs",
                headers={"X-API-Key": api_key, "Idempotency-Key": str(uuid.uuid4())},
                json={"payload": {"task": "demo"}},
            )
            return response.status_code

        with ThreadPoolExecutor(max_workers=5) as pool:
            status_codes = list(pool.map(send_request, range(5)))

    assert sorted(status_codes) == [201, 402, 402, 402, 402]

    with SessionLocal() as db:
        credits = db.scalar(select(Tenant.credits).where(Tenant.id == tenant_id))
        job_count = db.scalar(
            select(func.count()).select_from(Job).where(Job.tenant_id == tenant_id)
        )

    assert credits == 0
    assert job_count == 1


def test_concurrent_idempotent_requests(test_tenant, monkeypatch):
    tenant_id, api_key = test_tenant
    idempotency_key = str(uuid.uuid4())  

    monkeypatch.setattr("app.workers.job_worker.random.random", lambda: 0.9)

    with TestClient(app) as client:
        barrier = Barrier(5)

        def send_request(_):
            barrier.wait(timeout=10)
            return client.post(
                "/jobs",
                headers={"X-API-Key": api_key, "Idempotency-Key": idempotency_key},
                json={"payload": {"task": "demo"}},
            )

        with ThreadPoolExecutor(max_workers=5) as pool:
            responses = list(pool.map(send_request, range(5)))

    status_codes = sorted(response.status_code for response in responses)
    assert status_codes == [200, 200, 200, 200, 201]

    job_ids = {response.json()["id"] for response in responses}
    assert len(job_ids) == 1

    with SessionLocal() as db:
        credits = db.scalar(select(Tenant.credits).where(Tenant.id == tenant_id))
        job_count = db.scalar(
            select(func.count()).select_from(Job).where(Job.tenant_id == tenant_id)
        )

    assert credits == 0
    assert job_count == 1

def test_failed_job_refunds_exactly_once(test_tenant, monkeypatch):
    tenant_id, api_key = test_tenant

    monkeypatch.setattr("app.workers.job_worker.random.random", lambda: 0.1)
    # Stop the route from processing the job, so it stays PENDING
    monkeypatch.setattr("app.routers.jobs.process_job", lambda job_id: None)

    with TestClient(app) as client:
        response = client.post(
            "/jobs",
            headers={"X-API-Key": api_key, "Idempotency-Key": str(uuid.uuid4())},
            json={"payload": {"task": "demo"}},
        )

    assert response.status_code == 201
    job_id = uuid.UUID(response.json()["id"])

    def check(expected_status, expected_credits):
        with SessionLocal() as db:
            assert db.get(Job, job_id).status == expected_status
            assert db.get(Tenant, tenant_id).credits == expected_credits

    check(JobStatus.PENDING, 0)

    barrier = Barrier(5)

    def run_worker(_):
        barrier.wait(timeout=10)
        process_job(job_id)

    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(run_worker, range(5)))  

    check(JobStatus.FAILED, 1)

    process_job(job_id)
    check(JobStatus.FAILED, 1)