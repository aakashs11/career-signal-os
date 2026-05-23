# Career Signal OS API

FastAPI backend for the Career Signal OS job-search system.

## Local setup

1. Create a virtualenv and install deps:
   - `python3 -m venv .venv`
   - `. .venv/bin/activate`
   - `pip install -e ".[dev]"`
2. Run migrations:
   - `alembic upgrade head`
3. Start server:
   - `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
