from fastapi import APIRouter, BackgroundTasks, Depends, Header, Response, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_tenant, get_db
from app.models.tenant import Tenant
from app.schemas.job import JobCreate, JobResponse
from app.services.job_service import create_job,get_job
from app.workers.job_worker import process_job

import uuid

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def submit_job(
    job_in: JobCreate,
    response: Response,
    background_tasks: BackgroundTasks,
    idempotency_key: str = Header(alias="Idempotency-Key",max_length=255,min_length=1),
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    job, created = create_job(db, tenant.id, idempotency_key, job_in.payload)

    if created:
        background_tasks.add_task(process_job, job.id)
    else:
        response.status_code = status.HTTP_200_OK

    return job


@router.get("/{job_id}", response_model=JobResponse)
def read_job(
    job_id: uuid.UUID,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return get_job(db, job_id, tenant.id)