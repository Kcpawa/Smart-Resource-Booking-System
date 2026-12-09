# Smart Resource Booking System

A web application for booking shared resources such as meeting rooms, conference halls, workstations and equipment for specific time slots. It prevents double bookings (even when requests arrive at the same moment), keeps a full booking history and gives administrators control over resources, resource types, users and roles.

**Tech stack:** React 19 (Vite 8) · Python FastAPI · PostgreSQL · SQLAlchemy 2 · Alembic · Pydantic 2 · JWT

---

## Features

**Resources**
- Create, edit, enable/disable (or put under maintenance) and delete resources with name, type, location, capacity and description
- Admin-managed **resource types** (name + icon) instead of a fixed list
- Search, filter by type/status, sort and paginate

**Bookings**
- Book a resource by date and time on a 15-minute grid, with a day schedule showing free and booked slots
- Modify or cancel bookings (with a reason); statuses **Pending**, **Confirmed**, **Cancelled**
- Admin bookings are confirmed immediately; user bookings wait for an admin to confirm
- Full audit trail per booking (who changed what, and when)

**Validation**
- No overlapping bookings, enforced by a PostgreSQL exclusion constraint, so simultaneous requests can never create duplicates
- Start/end time checks: future start, end after start, 15 min – 12 h, at most 90 days ahead
- Disabled or maintenance resources cannot be booked
- Optimistic locking: two people editing the same booking cannot overwrite each other

**Dashboard**
- Total, available-now, booked-now and unavailable resources
- Upcoming, today's, pending and total bookings (own bookings for users, all for admins)
- Next 5 upcoming bookings and quick actions

**Users, roles and security**
- Registration and login with JWT access tokens (1 day) and rotating refresh tokens (7 days)
- Roles table (`ADMIN`, `USER`, plus custom roles); admins create users and assign roles
- Users only see their own bookings; other people's slots show as "booked" without details

---

## Project Structure

```
Smart_Resource_Booking_System/
├── backend/                              FastAPI application
│   ├── app/
│   │   ├── main.py                       App factory: middleware, routers, error handlers
│   │   ├── core/
│   │   │   ├── config.py                 Settings loaded from .env
│   │   │   ├── database.py               Engine, session, get_db dependency
│   │   │   ├── exceptions.py             Error classes, DB-constraint → HTTP mapping, handlers
│   │   │   ├── logging.py
│   │   │   └── security.py               Password hashing, JWT, refresh tokens
│   │   ├── models/
│   │   │   └── models.py                 All tables and enums (SQLAlchemy ORM)
│   │   ├── schemas/
│   │   │   └── schemas.py                All request/response schemas (Pydantic)
│   │   ├── repositories/                 Database queries only
│   │   │   ├── booking_repository.py
│   │   │   ├── refresh_token_repository.py
│   │   │   ├── resource_repository.py
│   │   │   ├── resource_type_repository.py
│   │   │   ├── role_repository.py
│   │   │   └── user_repository.py
│   │   ├── services/                     Business rules
│   │   │   ├── auth_service.py
│   │   │   ├── booking_service.py
│   │   │   ├── dashboard_service.py
│   │   │   ├── resource_service.py
│   │   │   ├── resource_type_service.py
│   │   │   ├── role_service.py
│   │   │   └── user_service.py
│   │   ├── api/
│   │   │   ├── deps.py                   DB session, pagination, current user, admin guard
│   │   │   └── v1/
│   │   │       ├── router.py             Mounts all endpoint modules under /api/v1
│   │   │       └── endpoints/
│   │   │           ├── auth.py
│   │   │           ├── bookings.py
│   │   │           ├── dashboard.py
│   │   │           ├── resource_types.py
│   │   │           ├── resources.py
│   │   │           ├── roles.py
│   │   │           └── users.py
│   │   └── utils/
│   │       ├── datetime_utils.py
│   │       └── query_utils.py
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/                     Migrations 0001 – 0006
│   ├── tests/                            Pytest suite (178 tests)
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   ├── test_bookings.py
│   │   ├── test_concurrency.py
│   │   ├── test_dashboard.py
│   │   ├── test_refresh_tokens.py
│   │   ├── test_resource_types.py
│   │   ├── test_resources.py
│   │   ├── test_roles.py
│   │   └── test_users.py
│   ├── alembic.ini
│   ├── requirements.txt                  Python dependencies (use this one)
│   └── .env                              Settings (database, JWT secret) – edit for your machine
│
├── frontend/                             React application (Vite)
│   ├── public/
│   ├── src/
│   │   ├── main.jsx                      Entry point (router + auth provider)
│   │   ├── App.jsx
│   │   ├── api/                          Axios client (token refresh) + one module per API
│   │   │   ├── client.js
│   │   │   ├── params.js
│   │   │   ├── authApi.js
│   │   │   ├── bookingApi.js
│   │   │   ├── dashboardApi.js
│   │   │   ├── resourceApi.js
│   │   │   ├── resourceTypeApi.js
│   │   │   ├── roleApi.js
│   │   │   └── userApi.js
│   │   ├── components/
│   │   │   ├── auth/                     AuthLayout
│   │   │   ├── bookings/                 BookingForm, BookingTable, BookingHistory,
│   │   │   │                             CancelBookingDialog, TimeSlotGrid
│   │   │   ├── common/                   Button, ConfirmDialog, ErrorMessage, Icon, Loader, Modal,
│   │   │   │                             Pagination, SearchFilterBar, StatusBadge, Toggle
│   │   │   ├── dashboard/                StatCard, UpcomingBookings
│   │   │   ├── layout/                   MainLayout, Navbar, Sidebar
│   │   │   ├── resources/                ResourceForm, ResourceTable, TypeIcon
│   │   │   ├── resourceTypes/            ResourceTypeForm
│   │   │   ├── roles/                    RoleBadge, RoleForm
│   │   │   └── users/                    PasswordResetForm, UserForm, UserTable
│   │   ├── context/AuthContext.jsx       Logged-in user, login/logout
│   │   ├── hooks/                        useBookings, useDebounce, usePagedList, useResources,
│   │   │                                 useResourceTypes, useRoles, useUsers
│   │   ├── pages/                        Dashboard, Bookings, NewBooking (create/edit), Resources,
│   │   │                                 ResourceTypes, Users, Roles, Login, Register, NotFound
│   │   ├── routes/                       AppRoutes, guards (RequireAuth, RequireAdmin, PublicOnly)
│   │   ├── utils/                        constants, dateUtils, validators
│   │   └── styles/global.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js                    Dev server + /api proxy to the backend
│
├── requirements.txt                      Older partial copy – use backend/requirements.txt
├── .gitignore
└── README.md
```

---

## Database

PostgreSQL schema, created by the Alembic migrations in `backend/alembic/versions`:

| Table | Purpose |
|---|---|
| `roles` | `ADMIN` (id 1), `USER` (id 2) and custom roles |
| `users` | Name, unique email (case-insensitive), bcrypt password hash, `role_id`, active flag |
| `resource_types` | Admin-managed categories with an icon (5 seeded: Meeting Room, Conference Hall, Workstation, Equipment, Other) |
| `resources` | Name (unique, case-insensitive), `type_id`, location, capacity, description, status `ACTIVE` / `INACTIVE` / `MAINTENANCE` |
| `bookings` | Resource, user, title, notes, start/end time, status, cancellation info, `version` for optimistic locking |
| `booking_history` | Append-only audit log: action, status change, field-level changes (JSONB), who and when |
| `refresh_tokens` | SHA-256 hashes of refresh tokens with expiry and revocation time |

Key constraints:
- `ex_bookings_no_overlap`: `EXCLUDE USING gist (resource_id WITH =, tstzrange(start_time, end_time, '[)') WITH &&) WHERE (status <> 'CANCELLED')`. No two active bookings of the same resource can overlap; back-to-back bookings are allowed.
- Check constraints for `end_time > start_time`, positive capacity and cancellation consistency.
- Foreign keys use `RESTRICT`, so roles, resource types, resources and users that are still referenced cannot be deleted.

---

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 14+ running locally, with an empty database named `booking_system`
- Node.js 20+

### 1. Backend

`backend/.env` is included in the repository with development values. Edit it for your machine (at least the database password in `DATABASE_URL`, and a new `JWT_SECRET_KEY` for any real deployment):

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
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\alembic upgrade head                       # create / update tables
.venv\Scripts\uvicorn app.main:app --reload --port 8000  # start the API
```

On macOS/Linux use `.venv/bin/` instead of `.venv\Scripts\`.

| URL | What |
|---|---|
| http://localhost:8000/docs | Interactive API docs (Swagger UI) |
| http://localhost:8000/api/v1/health | Health check (API + database) |

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev      # http://localhost:5173
```

The Vite dev server forwards `/api` requests to `http://127.0.0.1:8000`, so start the backend first.

Other scripts: `npm run build` (production build into `dist/`), `npm run preview`, `npm run format` (Prettier).

### 3. First admin

Register an account in the app (new accounts get the `USER` role), then promote it in PostgreSQL:

```sql
UPDATE users SET role_id = 1 WHERE email = 'you@example.com';  -- 1 = ADMIN
```

Sign out and in again to see the **Administration** menu.

### 4. Running the tests

```powershell
cd backend
.venv\Scripts\python -m pytest -q
```

The tests use a separate database, `booking_system_test`. It is dropped and recreated from the migrations at the start of every run, so the PostgreSQL user in `DATABASE_URL` needs permission to create databases. Your real data is never touched.

---

## Backend Architecture

```
HTTP request → api/endpoints → services → repositories → models → PostgreSQL
                    ↑               ↑
                 schemas      business rules
              (validation)  (overlaps, statuses, permissions)
```

- **endpoints**: thin; parse input, call a service, return a response
- **services**: all business rules (booking validation, status transitions, last-admin protection)
- **repositories**: the only layer that runs SQL/ORM queries
- **schemas**: request validation (unknown fields rejected) and response shapes

Every error has the same JSON shape:

```json
{ "error": { "code": "BOOKING_OVERLAP", "message": "The resource is already booked for an overlapping time slot.", "details": { "conflicts": [ ... ] } } }
```

Common codes: `VALIDATION_ERROR` (422), `UNAUTHORIZED` (401), `FORBIDDEN` (403), `*_NOT_FOUND` (404), `BOOKING_OVERLAP` / `CONCURRENT_MODIFICATION` / `*_NAME_TAKEN` / `*_IN_USE` (409), `RESOURCE_UNAVAILABLE` / `BOOKING_IN_PAST` / `INVALID_DURATION` (422).

---

## API Reference

All endpoints are under `/api/v1`. Everything except `health`, `auth/register`, `auth/login`, `auth/refresh` and `auth/logout` requires `Authorization: Bearer <access_token>`.

| Area | Endpoints | Access |
|---|---|---|
| Health | `GET /health` | Public |
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` | Public / signed in |
| Resources | `GET /resources`, `GET /resources/{id}`, `GET /resources/{id}/availability?start=&end=` | Signed in |
| | `POST /resources`, `PATCH /resources/{id}`, `PATCH /resources/{id}/status`, `DELETE /resources/{id}` | Admin |
| Resource types | `GET /resource-types`, `GET /resource-types/{id}` | Signed in |
| | `POST /resource-types`, `PATCH /resource-types/{id}`, `DELETE /resource-types/{id}` | Admin |
| Bookings | `GET /bookings`, `POST /bookings`, `GET /bookings/{id}`, `PATCH /bookings/{id}`, `POST /bookings/{id}/cancel`, `GET /bookings/{id}/history` | Signed in (own bookings; admins: all) |
| | `POST /bookings/{id}/confirm` | Admin |
| Dashboard | `GET /dashboard/summary` | Signed in |
| Users | `GET /users`, `POST /users`, `GET /users/{id}`, `PATCH /users/{id}`, `PUT /users/{id}/password`, `DELETE /users/{id}` | Admin |
| Roles | `GET /roles`, `POST /roles`, `GET /roles/{id}`, `PATCH /roles/{id}`, `DELETE /roles/{id}` | Admin |

List endpoints accept `page` and `page_size` (max 100) plus their own filters, e.g. `GET /bookings?scope=upcoming&status=PENDING&resource_id=3&search=sync`.

---

## Booking Rules

| Rule | Behaviour |
|---|---|
| Status | Admin bookings are `CONFIRMED` immediately; user bookings start `PENDING` until an admin confirms them. Pending bookings already hold their slot. |
| Overlaps | Rejected with `409 BOOKING_OVERLAP` (friendly pre-check plus the database constraint). Back-to-back bookings are allowed; cancelled bookings free their slot. |
| Times | Must include a timezone, start in the future, sit on a 15-minute grid, last 15 min – 12 h, and start at most 90 days ahead. Stored in UTC, shown in local time. |
| Resources | `INACTIVE` or `MAINTENANCE` resources cannot be booked (`422 RESOURCE_UNAVAILABLE`). |
| Modify | Only before the booking starts. Send the `version` you loaded; a stale version returns `409 CONCURRENT_MODIFICATION`. A user moving a booking sends it back to `PENDING`. |
| Cancel | Any time before it ends, with an optional reason. |
| Privacy | Users see only their own bookings; availability shows other people's slots as booked without details. |
| History | Every create, update, confirm and cancel is recorded in `booking_history`. |

---

## Authentication

- `POST /auth/login` returns an **access token** (JWT, valid 1 day) and a **refresh token** (valid 7 days).
- `POST /auth/refresh` exchanges a refresh token for a new pair; the old refresh token stops working (rotation).
- `POST /auth/logout` revokes the refresh token.
- Only a SHA-256 hash of each refresh token is stored. Disabling a user or resetting their password revokes all of their refresh tokens.
- The frontend renews the access token automatically when it expires, so users stay signed in for up to 7 days without activity.
- Registering does not sign the user in; they are sent to the login page.

## Roles and Resource Types

- **Roles**: `ADMIN` has full access; `USER` and any custom role have standard access. Built-in roles cannot be renamed or deleted, a role assigned to users cannot be deleted, and the last active admin cannot be demoted or disabled.
- **Resource types**: managed under **Administration → Resource types** (name + icon). A type that is still used by resources cannot be deleted (`409 RESOURCE_TYPE_IN_USE`).

---

## Configuration

Settings are read from `backend/.env`:

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | – | PostgreSQL connection string (`postgresql+psycopg://...`) |
| `JWT_SECRET_KEY` | – (required) | Secret for signing access tokens, at least 32 characters |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated allowed frontend origins |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Access token lifetime (1 day) |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `BOOKING_SLOT_MINUTES` | `15` | Booking time grid |
| `BOOKING_MIN_DURATION_MINUTES` | `15` | Shortest booking |
| `BOOKING_MAX_DURATION_HOURS` | `12` | Longest booking |
| `BOOKING_MAX_ADVANCE_DAYS` | `90` | How far ahead bookings can be made |
| `AVAILABILITY_MAX_RANGE_DAYS` | `31` | Longest range for the availability endpoint |
| `BCRYPT_ROUNDS` | `12` | Password hashing cost |