import uuid

from sqlalchemy import select

from app.database import SessionLocal
from app.models.job import Job, JobStatus

from app.models.tenant import Tenant

import random
import time

def process_job(job_id: uuid.UUID):
    db = SessionLocal()

    try:
        # Phase 1: claim the job
        job = db.scalar(
            select(Job)
            .where(Job.id == job_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if job is None or job.status != JobStatus.PENDING:
            db.rollback()  # release the lock
            return

        tenant_id = job.tenant_id  # needed for a refund in Phase 3
        job.status = JobStatus.PROCESSING
        db.commit()

        
        # Phase 2: simulate execution
        time.sleep(1)
        failed = random.random() < 0.25

        if failed:
            # Lock the tenant first, then the job
            tenant = db.scalar(
                select(Tenant)
                .where(Tenant.id == tenant_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )

            job = db.scalar(
                select(Job)
                .where(Job.id == job_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )

            if tenant is None or job is None or job.status != JobStatus.PROCESSING:
                db.rollback()
                return

            job.status = JobStatus.FAILED
            tenant.credits += 1
            db.commit()

        else:
            job = db.scalar(
                select(Job)
                .where(Job.id == job_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )

            if job is None or job.status != JobStatus.PROCESSING:
                db.rollback()  # release the lock
                return

            job.status = JobStatus.COMPLETED
            job.result = {"message": "Job completed successfully"}
            db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()