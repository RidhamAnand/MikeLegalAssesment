from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.database import Base, engine
from app.models.job import Job
from app.models.tenant import Tenant
from app.routers.jobs import router
from app.seed import seed_tenants
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting Application")
    print("Initialzing DB")
    Base.metadata.create_all(bind=engine)
    print("DB Initialized")
    seed_tenants()

    yield
    print("Stopping Application")

app = FastAPI(lifespan=lifespan)

app.include_router(router)
