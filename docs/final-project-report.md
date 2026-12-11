# Final Project Report — Eventora (Event Ticket Booking System)

## 1. Executive Summary

**Eventora** is a full-stack Event Ticket Booking System built for the Incubyte TDD Kata assessment using **FastAPI**, **SQLAlchemy 2.x**, **PostgreSQL**, **Alembic**, **React 19**, **Vite**, and **Tailwind CSS v4**. All 11 mandatory backend endpoints (plus `GET /api/auth/me` and `GET /health`), business rules, concurrency locking strategies, frontend SPA workflows, CI pipeline, and documentation have been implemented following genuine **Red-Green-Refactor** cycles.

## 2. Technology Stack & Observed Versions

- **Backend**: Python `3.12.6`, FastAPI `0.166.0`, Uvicorn `0.56.0`, SQLAlchemy `2.1.10`, psycopg `3.3.10`, Alembic `1.20.1`, Pydantic `2.14.4`, pydantic-settings `2.16.4`, PyJWT `2.15.1`, argon2-cffi `25.1.0`, Ruff `0.17.7`, Pytest `9.2.0`, pytest-cov `7.1.0`, HTTPX `0.29.0`.
- **Frontend**: React `19.3.1`, React Router DOM, Vite `8.4.0`, Tailwind CSS `4.3.5`, Lucide React `1.89.0`, ESLint `9.39.5`, Vitest `5.1.2`, React Testing Library.
- **Database & Tooling**: PostgreSQL `16` (Docker Compose + Alembic migrations), GitHub Actions CI, Playwright E2E specs.

## 3. Architecture & Implemented API Endpoints

Modular monolith (`Routers -> Dependencies -> Services -> Repositories -> SQLAlchemy Models -> PostgreSQL`):
- `POST /api/auth/register` (Public, `201`)
- `POST /api/auth/login` (Public, `200`)
- `GET /api/auth/me` (Authenticated, `200`)
- `POST /api/events` (Admin only, `201`)
- `GET /api/events` (Authenticated, `200`)
- `GET /api/events/search` (Authenticated, `200`)
- `PUT /api/events/{event_id}` (Admin only, `200`)
- `DELETE /api/events/{event_id}` (Admin only, `200`)
- `POST /api/events/{event_id}/book` (Authenticated, `201`)
- `POST /api/events/{event_id}/add-seats` (Admin only, `200`)
- `GET /api/bookings/me` (Authenticated, `200`)
- `POST /api/bookings/{booking_id}/cancel` (Booking owner only, `200`)
- `GET /health` (Operational liveness check, `200`)

## 4. Database, Business Rules & Concurrency

- **Tables**: `users`, `events`, `bookings` across three versioned Alembic migrations (`20261210_0001`, `20261211_0002`, `20261211_0003`).
- **Constraints**: Unique normalized `users.email`, case-insensitive unique index `ix_events_event_code_lower`, `Numeric(10, 2)` / `Numeric(12, 2)` monetary fields, non-negative seat/price checks, positive ticket check, `ON DELETE RESTRICT` foreign keys, soft deletion (`is_deleted`) for events with historical bookings.
- **Concurrency**: `SELECT ... FOR UPDATE` locks on `Event` during booking and seat addition, and consistent `(Event -> Booking)` lock acquisition order during cancellation to prevent overselling, double cancellation, and deadlocks.

## 5. Observed Test Results & Coverage

- **Full Backend Suite (`tests/unit/` + `tests/integration/` against PostgreSQL 16)**: **89 passed, 0 failed, 0 skipped** (`10.38s`), **91%** combined statement/branch coverage (`992` statements, `144` branches). Core models, auth dependencies, user repository, routers, security, and exceptions are at `100%`; services are at `92%–100%`. Notably, the real PostgreSQL concurrency test `test_concurrent_cancellations_restore_seats_only_once` caught an identity-map stale-read issue under concurrent cancellation, which was resolved with `.execution_options(populate_existing=True)` on row-locked `SELECT FOR UPDATE` queries.
- **Backend Lint & Format**: `ruff check .` passed (`All checks passed!`); `ruff format --check .` passed (`58 files already formatted`).
- **Alembic Online Migrations (`alembic upgrade head`)**: Applied all three migrations (`20261210_0001`, `20261211_0002`, `20261211_0003`) to PostgreSQL 16 (`event_booking_dev` and `event_booking_test`), and `scripts/seed_demo_data.py` seeded 4 demo events.
- **Frontend Lint, Tests & Build**: `eslint .` passed (`0` errors); `vitest run --coverage` **9 passed, 0 failed** (`77.53%` statement / `81.11%` line coverage); `vite build` passed (`930ms`).
- **Playwright E2E (`e2e/`)**: Specs created (`e2e/tests/eventora.spec.js`); browser-level Playwright installation/execution awaits running `npm install && npx playwright install chromium && npm run test:e2e`.

## 6. Security & Database Audit Summary

- **Verified Protections**: Argon2id hashing, strict PyJWT algorithm/claims/expiration verification, authoritative DB role checks (`require_admin`), `extra="forbid"` mass-assignment protection, SQLAlchemy parameterized `ILIKE` with wildcard escaping, `StrictInt` rejecting booleans/floats for tickets and seats, PostgreSQL `SELECT FOR UPDATE` + `populate_existing=True` concurrency locks, CORS origin allowlisting, no secrets committed in Git.
- **Production Limitations (Not Implemented / Out of Scope)**: Rate limiting on `/api/auth/login` and `/register`, HTTPS/TLS termination (handled by reverse proxy in production), `sessionStorage` JWT storage XSS exposure (mitigated over `localStorage` but not HttpOnly cookie), and centralized log aggregation/monitoring.

## 7. Submission Readiness

All backend unit + PostgreSQL integration tests, Alembic migrations, frontend unit/component tests, reports, CI workflow, architecture docs, and Git history are verified. Before final submission, the user must:
1. Run Playwright E2E (`cd e2e && npm install && npx playwright install chromium && npm run test:e2e`) and capture live screenshots into `screenshots/`.
2. Add unedited ChatGPT and Antigravity session exports into `prompts/` and complete the personal reflection under `## My AI Usage` in `README.md`.
