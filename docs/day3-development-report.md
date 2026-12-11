# Day 3 Development Report — Ticket Booking, Cancellation & Concurrency

## 1. Summary of Implemented Scope

Day 3 completed the entire mandatory 11-endpoint backend API by adding the `Booking` model, Alembic migration, atomic ticket booking, administrative seat additions, personal booking history, and ownership-enforced booking cancellation.

### Implemented Endpoints
- `POST /api/events/{event_id}/book` (Authenticated, `201 Created`) — Atomically locks the target `Event` row (`SELECT ... FOR UPDATE`), verifies the event has not started, validates sufficient seats, calculates `total_price` using fixed-precision `Decimal` (`ticket_price * tickets`), persists the `Booking` with `ticket_price_at_booking`, and decrements `available_seats`.
- `POST /api/events/{event_id}/add-seats` (Admin only, `200 OK`) — Atomically increments `available_seats` under row-level lock with strict positive integer validation (`StrictInt >= 1`).
- `GET /api/bookings/me` (Authenticated, `200 OK`) — Returns only the logged-in user's confirmed and cancelled bookings ordered newest first, with eager-loaded event metadata and preserved historical totals.
- `POST /api/bookings/{booking_id}/cancel` (Booking owner only, `200 OK`) — Verifies booking ownership (`403` even for admins who do not own the booking), acquires locks in consistent `(Event -> Booking)` order to prevent deadlocks, rejects already-cancelled (`409`) or already-started (`400`) bookings, marks `CANCELLED` with `cancelled_at`, and restores `available_seats` exactly once.

---

## 2. Concurrency & Transaction Integrity Strategy

- **Row-Level Locking (`SELECT FOR UPDATE`)**: Both `book_tickets` and `add_seats` lock the `Event` row inside the request transaction so concurrent seat deductions/additions serialize cleanly and never produce negative `available_seats`.
- **Deadlock Prevention**: `cancel_booking` acquires the `Event` lock before the `Booking` lock (`get_booking_with_event_for_update`), establishing a strict total lock ordering (`Event` -> `Booking`) across all transactional operations.
- **Database Safety Nets**: PostgreSQL `CHECK` constraints (`tickets >= 1`, `available_seats >= 0`, `total_price >= 0`) enforce invariants even below the application layer.

---

## 3. Verification Status

- **Backend Unit & API Tests**: `80 passed, 0 failed` (`tests/unit/`), `ruff check .` passed, OpenAPI schema exposes all 11 mandatory PDF endpoints plus `GET /api/auth/me` and `GET /health`.
- **Alembic Offline DDL (`alembic upgrade head --sql`)**: Verified `20261211_0003_create_bookings_table.py` generates valid PostgreSQL `booking_status` enum, `bookings` table, foreign keys (`ON DELETE RESTRICT`), and composite user-history index.
- **PostgreSQL Concurrency Integration Tests (`tests/integration/test_bookings_integration.py`)**: Written with multi-threaded `ThreadPoolExecutor` tests against independent sessions; execution pending local PostgreSQL availability.
