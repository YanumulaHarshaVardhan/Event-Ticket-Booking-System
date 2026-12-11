# Eventora — System Architecture & Flow Diagrams

All diagrams below reflect the implemented codebase across `backend/` and `frontend/`.

## 1. System Architecture

```mermaid
flowchart LR
    U["Customer or Admin Browser"] --> FE["React 19 + Vite + Tailwind SPA"]
    FE -->|"REST JSON + Bearer JWT"| API["FastAPI App (app/main.py)"]
    API --> AUTH_DEP["Auth Dependencies (get_current_user / require_admin)"]
    API --> ROUTERS["Routers (auth, events, bookings)"]
    ROUTERS --> AUTH_DEP
    ROUTERS --> SERVICES["Services (AuthService, EventService, BookingService)"]
    SERVICES --> REPOS["Repositories (UserRepository, EventRepository, BookingRepository)"]
    REPOS --> ORM["SQLAlchemy 2.x ORM Models"]
    ORM --> PG["PostgreSQL 16 Database"]
```

## 2. Authentication & Authorization Flow

```mermaid
sequenceDiagram
    participant C as Client / React SPA
    participant R as Auth Router
    participant S as AuthService
    participant DB as PostgreSQL (users)
    participant D as Auth Dependencies

    C->>R: POST /api/auth/register (name, email, password)
    R->>S: register_customer(payload)
    S->>DB: Lookup normalized email
    alt Email already exists
        S-->>C: 409 Conflict
    else New email
        S->>S: Hash password with Argon2id
        S->>DB: Insert User (role=CUSTOMER)
        S-->>C: 201 Created (UserResponse without password_hash)
    end

    C->>R: POST /api/auth/login (email, password)
    R->>S: authenticate_user(payload)
    S->>DB: Lookup normalized email
    S->>S: Verify Argon2id hash
    alt Invalid email or password
        S-->>C: 401 Unauthorized (Generic detail + WWW-Authenticate)
    else Valid credentials
        S-->>C: 200 OK (PyJWT access_token with sub, role, iat, exp)
    end

    C->>D: Protected Request (Authorization: Bearer JWT)
    D->>D: Verify signature, algorithm, exp, sub
    D->>DB: Fetch User by sub (authoritative DB role)
    alt Missing/invalid token or deleted user
        D-->>C: 401 Unauthorized
    else Admin route and role != ADMIN
        D-->>C: 403 Forbidden
    else Authorized
        D-->>R: Proceed with User
    end
```

## 3. Ticket Booking Transaction Flow

```mermaid
flowchart TD
    START["POST /api/events/:id/book"] --> AUTH["Authenticate user via get_current_user"]
    AUTH --> VAL["Validate tickets (StrictInt >= 1)"]
    VAL --> LOCK["Start DB transaction & SELECT Event FOR UPDATE"]
    LOCK --> EXISTS{"Event exists & not deleted?"}
    EXISTS -- "No" --> ERR404["Rollback -> 404 Event not found"]
    EXISTS -- "Yes" --> PAST{"event_datetime > now_utc?"}
    PAST -- "No" --> ERR400["Rollback -> 400 Past or started event"]
    PAST -- "Yes" --> SEATS{"available_seats >= tickets?"}
    SEATS -- "No" --> ERR409["Rollback -> 409 Not enough available seats"]
    SEATS -- "Yes" --> CALC["Calculate total_price = ticket_price * tickets (Decimal)"]
    CALC --> DEDUCT["Decrement available_seats & insert Booking (CONFIRMED)"]
    DEDUCT --> COMMIT{"Commit succeeds?"}
    COMMIT -- "Error" --> ROLLBACK["Rollback -> 500 Error"]
    COMMIT -- "Yes" --> OK["201 Created (BookingResponse)"]
```

## 4. Booking Cancellation Flow

```mermaid
flowchart TD
    START["POST /api/bookings/:id/cancel"] --> AUTH["Authenticate user via get_current_user"]
    AUTH --> FETCH["Lookup Booking by id"]
    FETCH --> FOUND{"Booking exists?"}
    FOUND -- "No" --> E404["404 Booking not found"]
    FOUND -- "Yes" --> OWNER{"booking.user_id == current_user.id?"}
    OWNER -- "No" --> E403["403 Only owner can cancel"]
    OWNER -- "Yes" --> LOCK["Lock Event FOR UPDATE, then Booking FOR UPDATE"]
    LOCK --> STATUS{"status == CANCELLED?"}
    STATUS -- "Yes" --> E409["Rollback -> 409 Already cancelled"]
    STATUS -- "No" --> STARTED{"event_datetime > now_utc?"}
    STARTED -- "No" --> E400["Rollback -> 400 Event already started"]
    STARTED -- "Yes" --> RESTORE["Set status=CANCELLED, cancelled_at=now, restore available_seats"]
    RESTORE --> COMMIT["Commit transaction -> 200 OK"]
```

## 5. Database Entity-Relationship Diagram

```mermaid
erDiagram
    USERS {
        uuid id PK
        string name
        string email UK
        string password_hash
        enum role
        timestamptz created_at
        timestamptz updated_at
    }
    EVENTS {
        uuid id PK
        string event_code UK
        string name
        string venue
        enum category
        timestamptz event_datetime
        numeric ticket_price
        int available_seats
        boolean is_deleted
        timestamptz deleted_at
        timestamptz created_at
        timestamptz updated_at
    }
    BOOKINGS {
        uuid id PK
        uuid user_id FK
        uuid event_id FK
        int tickets
        numeric ticket_price_at_booking
        numeric total_price
        enum status
        timestamptz booked_at
        timestamptz cancelled_at
    }

    USERS ||--o{ BOOKINGS : "places"
    EVENTS ||--o{ BOOKINGS : "receives"
```
