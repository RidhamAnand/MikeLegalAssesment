import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.models.job import JobStatus


class JobCreate(BaseModel):
    payload: dict[str, Any]


class JobResponse(BaseModel):
    id: uuid.UUID
    tenant_id: int
    idempotency_key: str
    payload: dict[str, Any]
    status: JobStatus
    result: dict[str, Any] | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)