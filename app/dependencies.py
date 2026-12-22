from app.database import SessionLocal
from app.models.tenant import Tenant
from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_tenant(
    x_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing API key")

    tenant = db.scalar(select(Tenant).where(Tenant.api_key == x_api_key))

    if tenant is None:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return tenant    