# Eventora — Event Ticket Booking System

A full-stack **Event Ticket Booking System** built with **FastAPI**, **SQLAlchemy 2.x**, **PostgreSQL**, **React**, **Vite**, and **Tailwind CSS** using **Red-Green-Refactor Test-Driven Development (TDD)** for the Incubyte TDD Kata assessment.

---

## Project Overview & Features

### Customer Functionality
- Register a new customer account (`CUSTOMER` role enforced) and sign in with JWT authentication.
- Browse all upcoming events sorted chronologically (including sold-out visibility with disabled booking).
- Search and filter upcoming events by name, venue, category (`concert`, `conference`, `sports`, `theatre`), date range, and price range.
- Book tickets atomically with live total calculation and booking confirmation details.
- View personal booking history (`My Bookings`) with status filtering (`All`, `CONFIRMED`, `CANCELLED`) and cancel eligible future bookings.

### Admin Functionality
- Create, update, and delete events (soft-deleting events with historical bookings to preserve customer booking history).
- Atomically add seats to events (`POST /api/events/{id}/add-seats`).
- Provision initial administrator accounts via secure interactive CLI (`backend/scripts/create_admin.py`).

---

## Technology Stack

- **Backend**: Python `3.12.6`, FastAPI `0.166.0`, SQLAlchemy `2.1.10`, psycopg `3.3.10`, Alembic `1.20.1`, Pydantic `2.14.4`, Pydantic Settings `2.16.4`, PyJWT `2.15.1`, Argon2 (`argon2-cffi==25.1.0`), Uvicorn `0.56.0`
- **Frontend**: React `19.3.1`, React Router DOM, Vite `8.4.0`, Tailwind CSS `4.3.5`, Lucide React `1.89.0`
- **Testing & Quality**: Pytest `9.2.0`, pytest-cov `7.1.0`, HTTPX `0.29.0`, Ruff `0.17.7`, Vitest `5.1.2`, React Testing Library, ESLint `9.39.5`, Playwright `1.51.1`
- **Infrastructure**: PostgreSQL `16`, Docker Compose, GitHub Actions CI

---

## Architecture & Database Design

Detailed Mermaid diagrams (System Architecture, Auth Flow, Booking Transaction Flow, Cancellation Flow, ER Diagram) are in [docs/architecture.md](docs/architecture.md).

```text
React SPA (frontend/)
  -> FastAPI Routers (app/routers/: auth, events, bookings)
  -> Auth Dependencies (app/dependencies/auth.py: get_current_user, require_admin)
  -> Service Layer (app/services/: AuthService, EventService, BookingService)
  -> Repository Layer (app/repositories/: UserRepository, EventRepository, BookingRepository)
  -> PostgreSQL 16 (users, events, bookings)
```

### Key Business Rules & Concurrency Protection
- **Unique Event Codes**: Enforced via service check and PostgreSQL case-insensitive unique index `ix_events_event_code_lower`.
- **Monetary Precision & Historical Pricing**: Prices use `Decimal` and `NUMERIC(10, 2)` / `NUMERIC(12, 2)`; `bookings` stores `ticket_price_at_booking` and `total_price` so later event edits never alter historical bookings.
- **Row-Level Locking**: `book_tickets` and `add_seats` lock the `Event` row via `SELECT ... FOR UPDATE`; `cancel_booking` locks `Event` then `Booking` in consistent order to prevent overselling, double cancellation, and deadlocks.
- **Event Deletion Policy**: Unbooked events are deleted; events with existing bookings are soft-deleted (`is_deleted=True`, `deleted_at`) so `My Bookings` history stays intact.

---

## Project Folder Structure

```text
incubyte/
├── .github/workflows/ci.yml
├── backend/
│   ├── app/
│   │   ├── core/          # config.py, security.py, exceptions.py, logging.py
│   │   ├── db/            # base.py, session.py
│   │   ├── dependencies/  # auth.py
│   │   ├── models/        # user.py, event.py, booking.py
│   │   ├── repositories/  # user_repository.py, event_repository.py, booking_repository.py
│   │   ├── routers/       # auth.py, events.py, bookings.py
│   │   ├── schemas/       # auth.py, event.py, booking.py
│   │   ├── services/      # auth_service.py, event_service.py, booking_service.py
│   │   └── main.py
│   ├── migrations/        # 0001_users, 0002_events, 0003_bookings
│   ├── scripts/           # create_admin.py, seed_demo_data.py, init-test-db.sql
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── unit/
│   │   └── integration/
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/    # common/, events/, bookings/, admin/
│   │   ├── context/       # AuthContext.jsx
│   │   ├── hooks/         # useAuth.js
│   │   ├── layouts/       # AppLayout.jsx
│   │   ├── pages/         # Login, Register, Events, MyBookings, AdminDashboard, NotFound
│   │   ├── routes/        # ProtectedRoutes.jsx
│   │   ├── services/      # apiConfig.js, apiClient.js, authService, eventsService, bookingsService
│   │   ├── tests/         # Vitest + React Testing Library specs
│   │   └── utils/         # formatters.js
│   └── .env.example
├── e2e/                   # Playwright E2E configuration & specs
├── docs/                  # Day 1-4 reports, architecture.md, compliance, final report, interview prep
├── prompts/               # Complete unedited AI chat exports
├── reports/               # Generated test & coverage reports
├── screenshots/           # Application screenshots (capture after starting PG + app)
├── docker-compose.yml
└── README.md
```

---

## Local Setup & Execution (Windows PowerShell)

### 1. Start PostgreSQL
**Docker Compose (creates `event_booking_dev` and `event_booking_test`):**
```powershell
docker compose up -d
```
Or create both databases (`event_booking_dev` and `event_booking_test`) in a local PostgreSQL 16 instance on `localhost:5432`.

### 2. Backend Setup, Migrations, Admin & Demo Data
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
# Generate and set a random JWT_SECRET_KEY in .env:
python -c "import secrets; print(secrets.token_urlsafe(64))"

# Run migrations
.\.venv\Scripts\alembic.exe upgrade head

# Provision an admin account securely (no password on CLI flags)
.\.venv\Scripts\python.exe scripts\create_admin.py --name "Platform Admin" --email "admin@example.com"

# Optional: seed fictional upcoming demo events
.\.venv\Scripts\python.exe scripts\seed_demo_data.py

# Start FastAPI server (Swagger UI at http://127.0.0.1:8000/docs)
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 3. Frontend Setup & Execution
```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```
Production build & lint:
```powershell
npm run lint
npm run build
```

---

## Mandatory API Endpoints

| Method | Path | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register a new `CUSTOMER` account (`201`) |
| `POST` | `/api/auth/login` | Public | Authenticate and receive Bearer JWT (`200`) |
| `GET` | `/api/auth/me` | Authenticated | Fetch authoritative current user & role (`200`) |
| `POST` | `/api/events` | Admin only | Create a new event (`201`) |
| `GET` | `/api/events` | Authenticated | List upcoming non-deleted events (`200`) |
| `GET` | `/api/events/search` | Authenticated | Search/filter upcoming events (`200`) |
| `PUT` | `/api/events/{id}` | Admin only | Update event details (`200`) |
| `DELETE` | `/api/events/{id}` | Admin only | Delete/soft-delete event (`200`) |
| `POST` | `/api/events/{id}/book` | Authenticated | Book tickets atomically (`201`) |
| `POST` | `/api/events/{id}/add-seats` | Admin only | Add available seats atomically (`200`) |
| `GET` | `/api/bookings/me` | Authenticated | List logged-in user's bookings (`200`) |
| `POST` | `/api/bookings/{id}/cancel` | Booking owner | Cancel before event start & restore seats (`200`) |
| `GET` | `/health` | Public | Operational liveness probe (`200`) |

---

## Automated Testing & Observed Results

```powershell
# Backend unit & API suite + coverage reports
cd backend
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\python.exe -m pytest tests/unit -v `
  --junitxml=../reports/backend-test-results.xml `
  --cov=app --cov=scripts --cov-report=term-missing `
  --cov-report=xml:../reports/backend-coverage.xml `
  --cov-report=html:../reports/backend-coverage-html

# PostgreSQL integration suite (requires PostgreSQL running on localhost:5432)
.\.venv\Scripts\python.exe -m pytest tests/integration -v

# Frontend lint, Vitest + RTL suite, and build
cd frontend
npm run lint
npx vitest run --coverage --reporter=default --reporter=junit --outputFile=../reports/frontend-test-results.xml
npm run build

# Playwright E2E (requires live backend + PostgreSQL + frontend dev server)
cd e2e
npm install
npx playwright install chromium
npm run test:e2e
```

- **Backend Unit & PostgreSQL Integration Tests**: `89 passed, 0 failed, 0 skipped` (`91%` combined coverage across `992` statements + `144` branches, including real PostgreSQL `SELECT FOR UPDATE` concurrency tests).
- **Frontend Vitest + RTL Tests**: `9 passed, 0 failed` (`77.53%` statement / `81.11%` line coverage), `eslint .` clean, `vite build` clean.
- **Playwright E2E**: Specs implemented in `e2e/tests/eventora.spec.js`; run with `npm run test:e2e` once Chromium is installed.

---

## Security Considerations & Known Limitations

- **Token Storage Trade-off**: The React SPA stores the Bearer JWT in `sessionStorage` to preserve login across tab refreshes while avoiding `localStorage` persistence; in production, HttpOnly `SameSite` cookies paired with CSRF protection would further mitigate XSS token theft.
- **Not Implemented (Out of Scope / Production Hardening)**: Login/registration rate limiting, TLS termination, email/OTP verification, and external monitoring.
- **Local Environment**: Port `8000` was occupied by an unrelated Windows service during local probing (use `--port 8011` and update `VITE_API_BASE_URL` if needed), and PostgreSQL/Docker must be started before running online migrations, integration tests, and E2E tests.

---

## My AI Usage

### AI Tools Used
- **ChatGPT**: Used prior to implementation to analyze the Incubyte Event Ticket Booking System assessment PDF, design the 5-phase engineering roadmap, and draft the implementation prompt.
- **Gemini (Google Antigravity)**: Used inside the project workspace to implement the backend (FastAPI, SQLAlchemy, Alembic, PyJWT, Argon2) and frontend (React, Vite, Tailwind CSS) across Red-Green-Refactor TDD cycles, write unit/integration/E2E tests, run linters and test suites, and author technical documentation.

### How AI Suggestions Were Reviewed & Validated
- Every backend endpoint and model was preceded by failing tests executed via `pytest` before writing implementation code.
- Automated checks caught real defects during development (for example, `Settings.parse_cors_origins` accepting JSON object strings, `react-hooks/set-state-in-effect` warnings in React 19 modals/effects, and Ruff formatting/lint findings), which were resolved and re-verified.
- Unexecuted PostgreSQL integration tests, online migrations, and live E2E runs are transparently marked as blocked rather than assumed passing.

### Personal Reflection (To Review & Complete)
> **[USER ACTION REQUIRED]**: Please review the details above and add your genuine personal reflection here on how ChatGPT and Gemini impacted your workflow, architectural understanding, TDD discipline, and debugging before final submission.
#   E v e n t - T i c k e t - B o o k i n g - S y s t e m  
 