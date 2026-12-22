from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job import Job, JobStatus
from app.models.tenant import Tenant

import uuid

def create_job(
    db: Session,
    tenant_id: int,
    idempotency_key: str,
    payload: dict[str, Any],
) -> tuple[Job,bool]:
    try:
       
        tenant = db.scalar(
            select(Tenant)
            .where(Tenant.id == tenant_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if tenant is None:
            raise HTTPException(401, "Tenant no longer exists")

        job = db.scalar(
            select(Job).where(
                Job.tenant_id == tenant_id,
                Job.idempotency_key == idempotency_key,
            )
        )

        if job is not None:
            if job.payload != payload:
                raise HTTPException(409, "Idempotency key used with a different payload")
            db.commit()  # release the lock
            return job,False

        if tenant.credits <= 0:
            raise HTTPException(402, "Insufficient credits")

        tenant.credits -= 1

        job = Job(
            tenant_id=tenant_id,
            idempotency_key=idempotency_key,
            payload=payload,
            status=JobStatus.PENDING,
        )
        db.add(job)
        db.commit()
        return job,True

    except Exception:
        db.rollback()
        raise


def get_job(db: Session, job_id: uuid.UUID, tenant_id: int) -> Job:
    job = db.scalar(
        select(Job).where(Job.id == job_id, Job.tenant_id == tenant_id)
    )

    if job is None:
        raise HTTPException(404, "Job not found")

    return job