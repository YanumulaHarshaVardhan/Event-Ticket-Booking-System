# Eventora — Event Ticket Booking System

A full-stack **Event Ticket Booking System** built with **FastAPI**, **SQLAlchemy 2.x**, **PostgreSQL**, **React**, **Vite**, and **Tailwind CSS** using **Red-Green-Refactor Test-Driven Development (TDD)** for the Incubyte TDD Kata assessment.

## Live Deployment

- **Combined Full-Stack App (Frontend + API)**: https://eventora-app-erfn.onrender.com
- **Interactive API Docs (Swagger UI)**: https://eventora-app-erfn.onrender.com/docs
- **Health Check**: https://eventora-app-erfn.onrender.com/health

---

## Project Overview & Features

### Customer Functionality
- Register a new customer account (`CUSTOMER` role enforced) and sign in with JWT authentication.
- Browse all upcoming events sorted chronologically (including sold-out visibility with disabled booking).
- Search and filter upcoming events by name, venue, category (`concert`, `conference`, `sports`, `theatre`), labeled date range (`From date` / `To date`), and price range.
- Book tickets atomically with live total calculation and booking confirmation details.
- View personal booking history (`My Bookings`) with status filtering (`All`, `CONFIRMED`, `CANCELLED`) and cancel eligible future bookings.

### Admin Functionality
- Create, update, and delete events (soft-deleting events with historical bookings to preserve customer booking history).
- Atomically add seats to events (`POST /api/events/{id}/add-seats`).
- Provision initial administrator accounts via secure interactive CLI (`backend/scripts/create_admin.py`).

---

## Application Screenshots

### 1. Login Page (`/login`)
Split-card authentication screen with Eventora branding, email/password inputs with show/hide password toggle, inline validation feedback, and JWT sign-in (`POST /api/auth/login`).
![Eventora Login Page](screenshots/01-login-page.jpg)

### 2. Create Account Page (`/register`)
Public customer registration page enforcing client-side validation (name, email format, 8–128 character password policy, and password confirmation) while always creating `CUSTOMER` accounts (`POST /api/auth/register`).
![Eventora Register Page](screenshots/02-register-page.jpg)

### 3. Events Dashboard & Multi-Filter Search (`/events`)
Compact hero banner with quick actions (`Browse Events`, `My Bookings`) above the live **Find Events** toolbar—supporting event name, venue/city, `From date` / `To date` range, `Min` / `Max` price range, multi-select category pills (`Concert`, `Conference`, `Sports`, `Theatre`), result counter, and `Clear Filters` reset.
![Eventora Events Dashboard](screenshots/03-events-dashboard.jpg)

### 4. Upcoming Event Cards & Availability States
Responsive equal-height event cards displaying category banners, unique event codes, category artwork thumbnails, availability badges (`Available`, `Limited availability`, `Sold out`), venue/date/time details, INR pricing, remaining seat counts, and disabled `Sold Out` state for zero-seat events.
![Eventora Event Cards](screenshots/04-event-cards-and-booking.jpg)

### 5. Booking Confirmation Modal
Atomic ticket booking confirmation dialog showing the generated Booking ID, event name and schedule, ticket quantity, `Decimal`-accurate total price, `CONFIRMED` status badge, and quick navigation to `Continue Browsing` or `View My Bookings`.
![Eventora Booking Confirmation](screenshots/05-booking-confirmation.jpg)

### 6. My Bookings & Cancellation History (`/bookings`)
Authenticated user's personal reservation history (`GET /api/bookings/me`) with status filter tabs (`All Bookings`, `Confirmed`, `Cancelled`), historical total prices preserved at booking time, and `Cancel Booking` actions (`POST /api/bookings/{id}/cancel`) for eligible future confirmed bookings.
![Eventora My Bookings](screenshots/06-my-bookings.jpg)

### 7. Admin Event Management Dashboard (`/admin`)
Role-protected management console (`ADMIN` role verified server-side) featuring live summary metrics (upcoming events, total available seats, sold-out count), instant search/category filtering, `+ Add Event` creation, and row-level `+ Seats`, `Edit`, and `Delete` actions.
![Eventora Admin Dashboard](screenshots/07-admin-dashboard.jpg)

### 8. Admin Edit Event Modal (`PUT /api/events/{id}`)
Pre-populated event update modal allowing administrators to edit `Event Code`, `Category`, `Event Name`, `Venue`, `Date`, `Time`, `Ticket Price (INR)`, and `Available Seats` while preserving existing booking history and historical prices.
![Eventora Admin Edit Event](screenshots/08-admin-edit-event.jpg)

---

## Technology Stack

- **Backend**: Python `3.12.6`, FastAPI `0.166.0`, SQLAlchemy `2.1.10`, psycopg `3.3.10`, Alembic `1.20.1`, Pydantic `2.14.4`, Pydantic Settings `2.16.4`, PyJWT `2.15.1`, Argon2 (`argon2-cffi==25.1.0`), Uvicorn `0.56.0`
- **Frontend**: React `19.3.1`, React Router DOM, Vite `8.4.0`, Tailwind CSS `4.3.5`, Lucide React `1.89.0`
- **Testing & Quality**: Pytest `9.2.0`, pytest-cov `7.1.0`, HTTPX `0.29.0`, Ruff `0.17.7`, Vitest `5.1.2`, React Testing Library, ESLint `9.39.5`, Playwright `1.51.1`
- **Infrastructure**: PostgreSQL `16`, Docker Compose, Render (Docker combined single-URL deployment), GitHub Actions CI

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
├── Dockerfile             # Combined multi-stage production image (frontend dist + FastAPI)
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
npx vitest run --reporter=default --reporter=junit --outputFile=../reports/frontend-test-results.xml
npm run build

# Playwright E2E (requires live backend + PostgreSQL + frontend dev server)
cd e2e
npm install
npx playwright install chromium
npm run test:e2e
```

- **Backend Unit & PostgreSQL Integration Tests**: `89 passed, 0 failed, 0 skipped` (`91%` combined coverage across `992` statements + `144` branches, including real PostgreSQL `SELECT ... FOR UPDATE` concurrency tests).
- **Frontend Vitest + RTL Tests**: `9 passed, 0 failed` (`3` test files, `7.26s`), `eslint .` clean, `vite build` clean.
- **Playwright E2E**: Specs implemented in `e2e/tests/eventora.spec.js`; run with `npm run test:e2e` once Chromium is installed.

---

## Security Considerations & Known Limitations

- **Token Storage Trade-off**: The React SPA stores the Bearer JWT in `sessionStorage` to preserve login across tab refreshes while avoiding `localStorage` persistence; in production, HttpOnly `SameSite` cookies paired with CSRF protection would further mitigate XSS token theft.
- **Not Implemented (Out of Scope / Production Hardening)**: Login/registration rate limiting, TLS termination, email/OTP verification, and external monitoring.
- **Local Environment**: Port `8000` may be occupied by an unrelated Windows service locally (use `--port 8011` and update `VITE_API_BASE_URL` if needed), and PostgreSQL must be started before running local migrations, integration tests, and E2E tests.

---

## My AI Usage

### Which AI Tools I Used
- **ChatGPT**: Used before coding to break down the Incubyte Event Ticket Booking System assessment requirements, structure the modular monolith layers, and plan the 5-phase TDD roadmap.
- **Gemini (Google Antigravity)**: Used inside my IDE throughout implementation for Red-Green-Refactor test-first development, FastAPI/SQLAlchemy/React coding, debugging runtime and deployment issues, and refining documentation.

### How I Used Them
- **Architecture & Requirements Breakdown**: I used ChatGPT to review the assessment brief and compare layered backend boundaries (`routers -> services -> repositories -> models`), while deciding on the core domain safeguards myself—such as `Decimal` pricing with historical booking snapshots, row-level `SELECT ... FOR UPDATE` locking for seat integrity, soft deletes when events have bookings, and keeping admin provisioning strictly CLI-only rather than exposing a public admin signup route.
- **Test-Driven Implementation**: Rather than generating the whole app at once, I used Gemini incrementally in Red-Green-Refactor cycles—writing failing `pytest` and `vitest` tests first for auth, event search, concurrency-safe bookings, and UI filters, running them to confirm expected failures, implementing the minimal clean solution, and committing small steps with explicit AI co-authorship trailers.
- **Debugging, Code Review & Deployment**: I used Gemini to help trace concrete issues I hit along the way—such as local PostgreSQL connection refusals when the service was stopped, CORS origin parsing, React 19 hook lint errors (`eslint`), Render PostgreSQL SSL connection issues during remote admin creation, and bundling the React build inside the FastAPI Docker image for a single combined URL on Render. Every change was verified by re-running `ruff`, `eslint`, `pytest`, `vitest`, `vite build`, and manually testing the live app.

### Reflection on How AI Impacted My Workflow
- AI compressed repetitive setup time—such as Alembic migration wiring, Pydantic schemas, Tailwind component styling, and test fixtures—which let me spend more attention on business invariants, security boundaries, and failure edge cases.
- Relying on automated checks and real execution remained critical: linters, strict tests, and live testing caught subtle bugs (for example, CORS config edge cases, empty/ambiguous date filter labels in the UI, and remote DB SSL failures) that generated code alone does not catch. Using AI as a fast pair programmer under strict TDD discipline made development noticeably faster without sacrificing ownership of the architecture or code quality.
