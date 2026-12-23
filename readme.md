# Job Processing API

FastAPI + PostgreSQL. Each new job costs 1 credit and runs in the background. Failed jobs are refunded.

Commands below are for PowerShell. Run them from the project root.

## 1. Create `.env`

Replace the `your_...` placeholders in this file and in the commands below.

```dotenv
POSTGRES_USER=your_user
POSTGRES_PASSWORD=your_password
POSTGRES_DB=your_db
DATABASE_URL=postgresql+psycopg://your_user:your_password@localhost:5432/your_db
```

## 2. Install dependencies

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt pytest httpx
```

On macOS or Linux, activate with `source .venv/bin/activate`.

## 3. Run with Docker

```powershell
docker compose up -d --build                  # build and start API + database
docker compose exec api python -m app.seed    # add test tenants
docker compose ps                             # check status
docker compose logs -f api                    # view logs (Ctrl+C to exit)
```

Open http://localhost:8000/docs.

## Run without Docker for the API (optional)

Use this instead of step 3:

```powershell
docker compose up -d db
uvicorn app.main:app --reload
```

In a second terminal, with the virtual environment activated:

```powershell
python -m app.seed
```

## 4. Use the API

Use an API key defined in `app/seed.py`.

```powershell
$headers = @{ "X-API-Key" = "your_api_key"; "Idempotency-Key" = "request-001" }
$job = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/jobs/ -Headers $headers -ContentType "application/json" -Body '{"payload": {"month": "December"}}'
Invoke-RestMethod -Uri "http://localhost:8000/api/jobs/$($job.id)" -Headers $headers
```

## 5. Run tests

Create the test database (once):

```powershell
docker compose up -d db
docker compose exec db createdb -U your_user jobs_test
```

Run the tests:

```powershell
$env:DATABASE_URL="postgresql+psycopg://your_user:your_password@localhost:5432/jobs_test"
python -c "from app.database import Base, engine; import app.models.tenant, app.models.job; Base.metadata.create_all(engine)"
python -m pytest tests -v
Remove-Item Env:DATABASE_URL
```

On macOS or Linux, use `export DATABASE_URL="..."` and `unset DATABASE_URL`.

The tests include 5 concurrent requests against a tenant with 1 credit: one gets 201 and four get 402.

## 6. Stop

```powershell
docker compose down       # keep data
docker compose down -v    # delete data
```