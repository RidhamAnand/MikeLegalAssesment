from app.database import SessionLocal
from app.models.tenant import Tenant


def seed_tenants():
    db = SessionLocal()

    try:
        tenants = [
            {"name": "Test Tenant", "api_key": "test-api-key", "credits": 100},
            {"name": "Low Credit Tenant", "api_key": "low-credit-api-key", "credits": 1},
        ]

        for data in tenants:
            tenant = db.query(Tenant).filter(
                Tenant.api_key == data["api_key"]
            ).first()

            if tenant is None:
                db.add(Tenant(**data))

        db.commit()

    finally:
        db.close()


if __name__ == "__main__":
    seed_tenants()