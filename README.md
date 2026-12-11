# Eventora — Event Ticket Booking System

A full-stack **Event Ticket Booking System** built with **FastAPI**, **SQLAlchemy 2.x**, **PostgreSQL**, **React**, **Vite**, and **Tailwind CSS** using strict **Red-Green-Refactor Test-Driven Development (TDD)** for the Incubyte TDD Kata assessment.

---

## Project Overview & Assessment Objective

The goal of this assessment is to design, build, and test a production-oriented RESTful Event Ticket Booking System demonstrating clean modular architecture, secure JWT authentication and role-based access control, atomic database transactions, responsive UI design, genuine TDD commit history, and transparent AI usage.

---

## Technology Stack

### Backend
- **Python 3.12** (`3.12.6`)
- **FastAPI** (`0.166.0`) + **Uvicorn** (`0.56.0`)
- **SQLAlchemy 2.x** (`2.1.10`) + **psycopg** (`3.3.10`)
- **PostgreSQL** (`16` via Docker Compose or local installation)
- **Alembic** (`1.20.1`)
- **Pydantic v2** (`2.14.4`) + **Pydantic Settings** (`2.16.4`)
- **PyJWT** (`2.15.1`) + **Argon2** (`argon2-cffi==25.1.0`)

### Testing & Code Quality
- **Pytest** (`9.2.0`), **Pytest-cov** (`7.1.0`), **HTTPX** (`0.29.0`)
- **Ruff** (`0.17.7`)
- **ESLint** (`9.39.5`)

### Frontend Foundation
- **React** (`19.3.1`), **Vite** (`8.4.0`), **Tailwind CSS** (`4.3.5`), **Lucide React** (`1.89.0`)

---

## Architecture Overview

The backend follows a modular monolithic architecture with clear separation of concerns:

```text
Client / React SPA
  -> FastAPI Routers (`app/routers/`)         # HTTP request/response mapping
  -> Auth Dependencies (`app/dependencies/`)   # JWT verification & RBAC guards
  -> Service Layer (`app/services/`)           # Business logic & orchestration
  -> Repository Layer (`app/repositories/`)    # SQLAlchemy persistence queries
  -> ORM Models (`app/models/`)                # PostgreSQL schema entities
  -> Core & DB (`app/core/`, `app/db/`)        # Config, Argon2/PyJWT, logging, sessions
```

---

## Project Folder Structure

```text
incubyte/
├── backend/
│   ├── app/
│   │   ├── core/          # config.py, security.py, exceptions.py, logging.py
│   │   ├── db/            # base.py, session.py
│   │   ├── dependencies/  # auth.py (get_current_user, require_admin)
│   │   ├── models/        # user.py
│   │   ├── repositories/  # user_repository.py
│   │   ├── routers/       # auth.py
│   │   ├── schemas/       # auth.py
│   │   ├── services/      # auth_service.py
│   │   └── main.py
│   ├── migrations/        # Alembic environment and versioned migrations
│   ├── scripts/           # create_admin.py, init-test-db.sql
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── unit/
│   │   └── integration/
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── services/      # apiConfig.js
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── eslint.config.js
│   ├── package.json
│   ├── vite.config.js
│   └── .env.example
├── docs/                  # Phase development reports
├── prompts/               # Unedited AI conversation history
├── reports/               # Pytest JUnit XML and coverage reports
├── screenshots/           # Application screenshots
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

## Prerequisites (Windows)

- **Python 3.12+** (if `python` points to the Windows Store alias, invoke your Python 3.12 executable directly or use `uv`)
- **Node.js 20+** and **npm**
- **PostgreSQL 16** (either via **Docker Desktop** + `docker compose`, or a native local PostgreSQL installation)
- **Git**

---

## Local Setup & Execution (Windows PowerShell)

### 1. PostgreSQL Setup

**Option A — Docker Compose (creates both `event_booking_dev` and `event_booking_test`):**
```powershell
docker compose up -d
```

**Option B — Local PostgreSQL Installation:**
Ensure PostgreSQL is listening on `localhost:5432` and create both databases:
```sql
CREATE DATABASE event_booking_dev;
CREATE DATABASE event_booking_test;
```

### 2. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Copy `backend\.env.example` to `backend\.env` and set a cryptographically strong `JWT_SECRET_KEY`:
```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

### 3. Database Migrations

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
```

### 4. Create an Administrator Account

Use the interactive CLI script (prompts securely without echoing the password; never promotes an existing customer):
```powershell
cd backend
.\.venv\Scripts\python.exe scripts\create_admin.py --name "Platform Admin" --email "admin@example.com"
```

### 5. Run Backend API & Swagger Docs

```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
- **API Base URL**: `http://localhost:8000`
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **Health Check**: `GET http://localhost:8000/health`

### 6. Frontend Setup & Execution

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```
Production build & linting:
```powershell
npm run lint
npm run build
```

### 7. Run Automated Tests & Quality Checks

```powershell
cd backend
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .

# Unit tests with JUnit XML, Coverage XML, and HTML reports
.\.venv\Scripts\python.exe -m pytest tests/unit -v `
  --junitxml=../reports/backend-test-results.xml `
  --cov=app --cov=scripts --cov-report=term-missing `
  --cov-report=xml:../reports/backend-coverage.xml `
  --cov-report=html:../reports/backend-coverage-html

# PostgreSQL integration tests (requires running PostgreSQL with event_booking_test DB)
.\.venv\Scripts\python.exe -m pytest tests/integration -v
```

---

## Current Implementation Status & Roadmap

- **Day 1 (Implemented, pending local PostgreSQL execution for integration suite & online migration)**:
  - Fresh repository initialization, `.gitignore`, Docker Compose PostgreSQL setup
  - Centralized Pydantic Settings configuration & test-DB isolation safeguards
  - SQLAlchemy 2.x PostgreSQL engine/session management & Alembic initial migration (`users` table)
  - `GET /health`, `POST /api/auth/register`, `POST /api/auth/login`
  - `get_current_user` (PyJWT) & `require_admin` (authoritative DB role check) dependencies
  - Interactive `scripts/create_admin.py` CLI
  - React + Vite + Tailwind CSS + ESLint frontend foundation
- **Day 2 (Pending)**: Event database model, Admin event CRUD, upcoming events listing, search & filtering.
- **Day 3 (Pending)**: Booking model, atomic ticket booking with PostgreSQL row locking, concurrency tests, `add-seats`, `GET /api/bookings/me`, and booking cancellation.
- **Day 4 (Pending)**: Complete React SPA pages (Login, Register, Events Dashboard, Booking Modal, My Bookings, Admin Dashboard) and Vitest/RTL tests.
- **Day 5 (Pending)**: Playwright E2E suite, security/performance audits, screenshots, CI workflow, architecture Mermaid docs, and final submission bundle.

---

## My AI Usage

### AI Tools Used
- **ChatGPT**: Used prior to coding to analyze the Incubyte Event Ticket Booking System PDF, structure the 5-phase engineering roadmap, and prepare the implementation prompt.
- **Gemini (Google Antigravity)**: Used inside the project workspace to implement Day 1 modules following Red-Green-Refactor TDD cycles, write unit and PostgreSQL integration tests, configure linting/tooling, scaffold the React + Vite + Tailwind frontend shell, and draft documentation.

### How AI Suggestions Were Reviewed & Validated
- Every backend feature was preceded by an automated failing test executed with `pytest` before writing implementation code.
- A real edge-case defect in `Settings.parse_cors_origins` (accepting JSON object strings such as `'{"not": "a-list"}'` as a comma-separated string) was caught by expanding unit tests and fixed.
- All code was checked against `ruff check`, `ruff format --check`, `eslint .`, `vite build`, live Uvicorn/Vite startup probes, and the Incubyte PDF requirements.
- Unexecuted PostgreSQL integration tests and online Alembic migrations are explicitly flagged as blocked until a local PostgreSQL/Docker instance is available, rather than assumed passing.

### Personal Reflection (To Review & Complete)
> **[USER ACTION REQUIRED]**: Please review the AI usage details above and add your genuine personal reflection here on how ChatGPT and Gemini impacted your design decisions, TDD workflow, debugging speed, and code verification before final submission.
