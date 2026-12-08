# Smart Resource Booking System

A web application for booking shared resources (meeting rooms, conference halls, workstations, etc.) for specific time slots, with availability management, overlap prevention and booking history.

**Tech stack:** React.js (Vite) · Python FastAPI · PostgreSQL · SQLAlchemy · Alembic

---

## Project Structure

```
Smart_Resource_Booking_System/
│
├── backend/                         # FastAPI application
│   ├── app/
│   │   ├── main.py                  # App entrypoint, middleware, routers, exception handlers
│   │   ├── core/                    # Cross-cutting concerns
│   │   │   ├── config.py            #   Environment-based settings
│   │   │   ├── database.py          #   Engine, session, get_db dependency
│   │   │   ├── exceptions.py        #   Domain exceptions + global handlers
│   │   │   └── logging.py
│   │   ├── models/                  # SQLAlchemy ORM models (DB tables)
│   │   │   └── models.py            # all tables + enums in one file
│   │   ├── schemas/                 # Pydantic request/response schemas (validation)
│   │   │   └── schemas.py           # all request/response schemas in one file
│   │   ├── repositories/            # Data-access layer (queries only)
│   │   │   ├── user_repository.py
│   │   │   ├── resource_repository.py
│   │   │   └── booking_repository.py
│   │   ├── services/                # Business logic & validation rules
│   │   │   ├── resource_service.py
│   │   │   ├── booking_service.py
│   │   │   └── dashboard_service.py
│   │   ├── api/
│   │   │   ├── deps.py              # Shared dependencies
│   │   │   └── v1/
│   │   │       ├── router.py        # Aggregates all v1 endpoints
│   │   │       └── endpoints/
│   │   │           ├── users.py
│   │   │           ├── resources.py
│   │   │           ├── bookings.py
│   │   │           └── dashboard.py
│   │   └── utils/
│   │       └── datetime_utils.py
│   ├── alembic/                     # Database migrations
│   │   ├── env.py
│   │   └── versions/
│   ├── alembic.ini
│   ├── tests/                       # Pytest suite
│   │   ├── conftest.py
│   │   ├── test_resources.py
│   │   ├── test_bookings.py
│   │   ├── test_concurrency.py
│   │   └── test_dashboard.py
│   ├── requirements.txt             # All Python dependencies
│   └── .env                         # Local settings (DB credentials) - not committed
│
├── frontend/                        # React (Vite) application
│   ├── public/
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── routes/AppRoutes.jsx
│   │   ├── api/                     # Axios client + per-module API calls
│   │   │   ├── client.js
│   │   │   ├── resourceApi.js
│   │   │   ├── bookingApi.js
│   │   │   └── dashboardApi.js
│   │   ├── components/
│   │   │   ├── common/              # Button, Modal, Loader, ErrorMessage, StatusBadge, SearchFilterBar
│   │   │   ├── layout/              # Navbar, Sidebar, MainLayout
│   │   │   ├── resources/           # ResourceCard, ResourceForm, ResourceTable
│   │   │   ├── bookings/            # BookingForm, BookingTable, TimeSlotGrid, BookingHistory
│   │   │   └── dashboard/           # StatCard, UpcomingBookings
│   │   ├── pages/                   # Dashboard, Resources, Bookings, NewBooking (create/edit),
│   │   │                            # Users, Roles, Login, Register, NotFound
│   │   ├── hooks/                   # useResources, useBookings, useDebounce
│   │   ├── context/                 # AuthContext
│   │   ├── utils/                   # constants, dateUtils, validators
│   │   └── styles/global.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

## Running the Backend

Prerequisites: Python 3.11+ and PostgreSQL running locally with an empty database named `booking_system`.

Create `backend/.env` (it is not committed) containing:

```
DATABASE_URL=postgresql+psycopg://postgres:<password>@localhost:5432/booking_system
JWT_SECRET_KEY=<random string of at least 32 characters>
CORS_ORIGINS=http://localhost:5173
ACCESS_TOKEN_EXPIRE_MINUTES=1440
REFRESH_TOKEN_EXPIRE_DAYS=7
```

Generate a secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

```powershell
cd backend

# 1. One-time setup
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

# 2. Create / update database tables (run after every new migration)
.venv\Scripts\alembic upgrade head

# 3. Start the API (auto-reloads on code changes)
.venv\Scripts\uvicorn app.main:app --reload --port 8000
```

| URL | What |
|---|---|
| http://localhost:8000/docs | Interactive API docs (Swagger UI) |
| http://localhost:8000/api/v1/health | Health check (API + database) |

**First admin:** register an account in the app, then promote it in PostgreSQL:

```sql
UPDATE users SET role_id = 1 WHERE email = 'you@example.com';  -- 1 = ADMIN
```

## Running the Frontend

Prerequisites: Node.js 20+. Start the backend first: the dev server forwards `/api` requests to `http://127.0.0.1:8000`.

```powershell
cd frontend
npm install      # one-time setup
npm run dev      # http://localhost:5173
```

## Backend Layering

```
HTTP request → api/endpoints → services → repositories → models → PostgreSQL
                    ↑               ↑
                 schemas      business rules
              (validation)  (overlap, status, enable/disable)
```

- **endpoints** – thin: parse input, call a service, return a response.
- **services** – all business rules (booking validation, overlap prevention, status transitions).
- **repositories** – the only layer that writes SQL/ORM queries.
- **Double-booking protection** – enforced at the database level with a PostgreSQL `EXCLUDE USING gist` constraint on `(resource_id, tstzrange(start_time, end_time))`, so concurrent requests cannot produce duplicate reservations even if application checks race.

## Booking Rules

| Rule | Behaviour |
| --- | --- |
| Status | Admin bookings are `CONFIRMED` immediately; user bookings start `PENDING` until an admin confirms them. Pending bookings already hold their slot. |
| Overlaps | Rejected with `409 BOOKING_OVERLAP` (pre-check + PostgreSQL exclusion constraint). Back-to-back bookings are allowed; cancelled bookings free their slot. |
| Times | Must include a timezone, start in the future, sit on a 15-minute grid, last 15 min – 12 h, and start at most 90 days ahead. |
| Resources | Disabled or maintenance resources cannot be booked (`422 RESOURCE_UNAVAILABLE`). |
| Modify | Only before the booking starts. Send the `version` you loaded; a stale version returns `409 CONCURRENT_MODIFICATION`. A user moving a booking sends it back to `PENDING`. |
| Cancel | Any time before it ends, with an optional reason. |
| Privacy | Users see only their own bookings; availability shows other people's slots as "booked" without details. |
| History | Every create / update / confirm / cancel is recorded in `booking_history` (who, when, what changed). |

Main endpoints: `GET/POST /api/v1/bookings`, `GET/PATCH /api/v1/bookings/{id}`, `POST /api/v1/bookings/{id}/cancel`, `POST /api/v1/bookings/{id}/confirm` (admin), `GET /api/v1/bookings/{id}/history`, `GET /api/v1/resources/{id}/availability`, `GET /api/v1/dashboard/summary`. Full docs at http://127.0.0.1:8000/docs.

## Resource Types

Resource types (Meeting Room, Conference Hall, ...) live in the `resource_types` table, not in code. Admins manage them under **Administration → Resource types** (name + icon); every signed-in user can list them. A type that is still used by resources cannot be deleted (`409 RESOURCE_TYPE_IN_USE`). Endpoints: `GET/POST /api/v1/resource-types`, `GET/PATCH/DELETE /api/v1/resource-types/{id}`. Resources reference a type with `type_id`.

## Authentication

- `POST /api/v1/auth/login` returns an **access token** (JWT, valid 1 day) and a **refresh token** (valid 7 days).
- `POST /api/v1/auth/refresh` exchanges a refresh token for a new pair; the old refresh token stops working (rotation).
- `POST /api/v1/auth/logout` revokes the refresh token.
- Only a SHA-256 hash of each refresh token is stored (`refresh_tokens` table). Disabling a user or resetting their password revokes all of their refresh tokens.
- Lifetimes are set in `.env`: `ACCESS_TOKEN_EXPIRE_MINUTES=1440`, `REFRESH_TOKEN_EXPIRE_DAYS=7`.
- The frontend renews the access token automatically when it expires, so users stay signed in for up to 7 days of inactivity.
