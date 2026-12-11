# Day 2 Development Report — Event Management, Search & Admin Operations

## 1. Summary of Implemented Scope

Day 2 added the `Event` domain entity, Alembic migration, admin event management endpoints, upcoming event listing, and multi-criteria search/filtering using Red-Green-Refactor TDD cycles.

### Implemented Endpoints
- `POST /api/events` (Admin only, `201 Created`) — Creates an event with strict Decimal (`Numeric(10, 2)`) pricing, integer seat validation, timezone-aware UTC datetime normalization, and case-insensitive unique `event_code` enforcement (`409 Conflict` on duplicate/concurrent race).
- `GET /api/events` (Authenticated, `200 OK`) — Returns non-deleted upcoming events ordered chronologically, including sold-out events (`available_seats == 0`) and excluding past events.
- `GET /api/events/search` (Authenticated, `200 OK`) — Supports case-insensitive `name`/`venue` matching (with SQL LIKE wildcard escaping), `category`, `start_date`/`end_date`, and `min_price`/`max_price` filters, rejecting inverted ranges (`422`).
- `PUT /api/events/{event_id}` (Admin only, `200 OK`) — Full replacement update allowing an event to retain its own `event_code` while rejecting collisions with other events (`409`) and missing events (`404`).
- `DELETE /api/events/{event_id}` (Admin only, `200 OK`) — Removes unbooked events directly and **soft-deletes** (`is_deleted=True`, `deleted_at`) events that have historical bookings so booking history is never lost via cascading deletes.

---

## 2. Key Decisions & Semantics

- **Date-Range Boundary Semantics**: `start_date` / `end_date` accept either `YYYY-MM-DD` dates (`start_date` normalized to `00:00:00Z`, `end_date` to `23:59:59.999999Z`) or full timezone-aware ISO-8601 timestamps converted to UTC.
- **Route Ordering**: `GET /api/events/search` is registered before `/{event_id}` routes so `"search"` is never matched as a UUID path parameter.
- **Monetary Precision**: Ticket prices use `Decimal` (`Numeric(10, 2)`) with a non-negative constraint (`>= 0.00`) and max 2 decimal places; floating-point arithmetic is avoided.

---

## 3. Verification Status

- **Backend Unit & API Tests**: `73 passed, 0 failed` (`tests/unit/`), `ruff check .` passed.
- **Alembic Offline DDL (`alembic upgrade head --sql`)**: Verified `20261211_0002_create_events_table.py` generates valid PostgreSQL `event_category` enum, `events` table, check constraints, and `ix_events_event_code_lower` unique index.
- **PostgreSQL Integration Tests (`tests/integration/test_events_integration.py`)**: Written; execution pending local PostgreSQL availability.
