# Doctor Availability Scheduler Platform

A 6-hour hackathon project built by a 5-agent team using **FastAPI**, **SQLite (`sqlite3` + raw SQL)**, **Pandas**, **pytest/HTTPX**, and **React + Vite + Tailwind CSS + Axios**.

## Repository Structure

```text
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── schema.sql
│   ├── requirements.txt
│   ├── routers/
│   ├── services/
│   ├── data/
│   └── tests/
├── frontend/
├── API_CONTRACTS.md
├── ARCHITECTURE.md
└── README.md
```

## Quick Start (Backend)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

- API base URL: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

## Running Tests

```bash
cd backend
pytest
```

Tests automatically use an isolated temporary SQLite database via the `DATABASE_PATH` environment variable configured in `backend/tests/conftest.py`.

## Git Workflow

- `main` — stable submission (Agent 1 merges final release)
- `develop` — integration branch (Agent 1 reviews PRs)
- `feature/backend-foundation` — Agent 1
- `feature/doctor-clinic` — Agent 2
- `feature/availability-leaves` — Agent 3
- `feature/appointments` — Agent 4
- `feature/frontend` — Agent 5

Before starting work on a feature branch:
```bash
git fetch origin
git checkout develop
git pull origin develop
git checkout -b <your-feature-branch>
```
