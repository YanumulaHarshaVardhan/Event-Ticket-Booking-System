# Day 1 Development Report — Foundation, Authentication & Authorization

## 1. Summary of Implemented Scope

Day 1 established the modular monorepo foundation, centralized environment validation, SQLAlchemy 2.x + Alembic persistence layer for `User`, Argon2id password hashing, PyJWT authentication, role-based access control (`CUSTOMER` and `ADMIN`), secure interactive admin CLI provisioning, and the React + Vite + Tailwind CSS frontend shell.

### Implemented Endpoints
- `GET /health` — Operational liveness check returning `{"status": "ok"}`.
- `POST /api/auth/register` — Public customer registration (`201 Created`), enforcing email normalization, blank-name rejection, 8–128 character password policy, `extra="forbid"` mass-assignment protection (rejecting `role`), Argon2id hashing, and `409 Conflict` for duplicate/concurrent registrations.
- `POST /api/auth/login` — Credential authentication (`200 OK`) returning a signed JWT (`sub`, `role`, `iat`, `exp`) with configurable expiration (default 30 minutes) and uniform `401 Unauthorized` responses (`WWW-Authenticate: Bearer`) for unknown emails and wrong passwords.

### Reusable Security Dependencies & CLI
- `get_current_user` (`app/dependencies/auth.py`) — Strictly validates Bearer scheme, JWT signature, expiration, required claims (`sub`, `iat`, `exp`), configured algorithm, UUID format, and authoritative database user lookup.
- `require_admin` (`app/dependencies/auth.py`) — Enforces `UserRole.ADMIN` from the database record (ignoring stale role claims in JWTs), returning `403 Forbidden` for customers.
- `scripts/create_admin.py` — Interactive CLI prompting for password via `getpass.getpass`, hashing with Argon2id, validating inputs, and rejecting duplicate emails without promoting existing customer accounts.

---

## 2. Key Architectural Decisions

1. **Argon2id via `argon2-cffi`**: Chosen directly over `passlib` (which is unmaintained on Python 3.12+) for clean, modern Argon2id hashing and verification.
2. **Authoritative DB Role on Every Authenticated Request**: `get_current_user` loads the `User` row from PostgreSQL via `sub`, and `require_admin` checks `current_user.role == UserRole.ADMIN` so role demotions or deletions take effect immediately.
3. **Strict Schema Input Guards (`extra="forbid"` + `StrictStr`)**: Prevents mass-assignment attempts (`role: "ADMIN"`) and implicit boolean/integer coercion in Pydantic v2 schemas.
4. **Test Database Safety Guard (`verify_test_database_url`)**: Refuses to run integration setup unless `TEST_DATABASE_URL` differs from `DATABASE_URL` and includes `"test"` in the database name.
5. **Tailwind CSS v4 + ESLint 9**: Configured `@tailwindcss/vite` alongside ESLint (`eslint .`) in `frontend/` so linting matches assessment tooling expectations.

---

## 3. Verification Results (Observed)

| Check | Scope | Result | Details |
| :--- | :--- | :--- | :--- |
| Backend Unit & API Tests | `tests/unit/` | **49 passed, 0 failed** | Executed after final Day 1 edit (`3.57s`) |
| Backend Code Coverage | `app/` + `scripts/` (unit suite) | **91%** (442 stmts, 41 miss, 64 branches, 7 partial) | `user_repository.py` (40%) and `db/session.py` factory lines require live PostgreSQL |
| Ruff Lint & Format | `backend/` | **Passed** | `All checks passed!`, `38 files already formatted` |
| Alembic Offline DDL | `alembic upgrade head --sql` | **Passed** | Generated valid PostgreSQL `CREATE TYPE user_role` and `CREATE TABLE users` DDL |
| Live Uvicorn + Swagger Probe | `app.main:app` on port `8011` | **Passed** | `/health` -> `ok`, `/docs` -> `200`, `/openapi.json` -> `200` (port `8000` was occupied by an unrelated local process) |
| Frontend Lint & Prod Build | `frontend/` | **Passed** | `eslint .` clean; `vite build` succeeded in `3.50s` |
| Vite Dev Server Probe | `npm run dev` on port `5173` | **Passed** | Served HTTP `200` |
| PostgreSQL Integration Tests | `tests/integration/` (5 tests) | **BLOCKED (5 errors)** | `Connection refused` at `127.0.0.1:5432` — PostgreSQL/Docker is not installed/running locally |
| Alembic Online Migration | `alembic upgrade head` | **BLOCKED** | Requires running PostgreSQL instance |

---

## 4. Known Limitations & Blockers for Day 1 Gate

1. **No Local PostgreSQL or Docker Installation**: Neither `docker` nor `psql`/PostgreSQL is installed or listening on `localhost:5432` in the current environment. As a result, `alembic upgrade head` (online) and `tests/integration/test_auth_integration.py` (DB constraints, real concurrent registration, DB-backed `create_admin.py`) could not execute yet.
2. **Pre-existing Service on Port 8000**: Port `8000` had an unrelated local listener returning `404` during live probing; probing Uvicorn on port `8011` succeeded.
3. **AI Conversation History**: The `prompts/` directory needs the user's exported ChatGPT planning conversation and final Antigravity session transcript prior to final submission.
