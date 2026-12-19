<<<<<<< HEAD
<<<<<<< HEAD
# HelpDesk Pro — IT Service Desk & Ticket Management System

A full-stack IT service desk platform for employees, support agents, and administrators. It covers the complete ticket lifecycle — creation, triage, assignment, collaboration, resolution, closure, and audit — with role-based dashboards, live analytics, notifications, and a documented REST API.

Built with **Django + Django REST Framework + PostgreSQL** on the backend and **React 19 + Vite + Tailwind CSS** on the frontend.

---

## Table of contents

- [Screenshots](#screenshots)
- [Feature overview](#feature-overview)
- [Role capabilities](#role-capabilities)
- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Demo accounts](#demo-accounts)
- [Environment variables](#environment-variables)
- [API reference](#api-reference)
- [Ticket workflow](#ticket-workflow)
- [Testing](#testing)
- [Deployment](#deployment)
- [Security notes](#security-notes)
- [Project structure](#project-structure)

---

## Screenshots

| Login | Employee dashboard |
| --- | --- |
| ![Login](screenshots/01-login.png) | ![Employee dashboard](screenshots/02-employee-dashboard.png) |

| Ticket detail | Admin analytics |
| --- | --- |
| ![Ticket detail](screenshots/04-employee-ticket-detail.png) | ![Admin analytics](screenshots/13-admin-analytics.png) |

| Agent dashboard | Audit history |
| --- | --- |
| ![Agent dashboard](screenshots/07-agent-dashboard.png) | ![Audit history](screenshots/14-admin-audit.png) |

Additional screenshots for every page (including mobile) are in [`screenshots/`](screenshots).

---

## Feature overview

- **Authentication** — email-based registration and login, JWT access/refresh tokens, token rotation and blacklisting, persistent sessions with automatic refresh, protected routes.
- **Ticket management** — create, view, search, filter, sort, update, assign, accept, resolve, close, and reopen tickets with server-enforced state transitions.
- **Collaboration** — threaded ticket comments, resolution notes, full ticket history, and in-app notifications.
- **Role-based access control** - enforced in the API (not just hidden in the UI). Employees can only see their own tickets; agents see the open/assigned triage queue plus their own tickets; admins see everything.
- **Dashboards** — separate employee, agent, and admin dashboards driven entirely by backend statistics (no placeholder numbers).
- **Analytics** — ticket volume trends, status/priority/category breakdowns, and agent workload computed from the database.
- **User administration** — create users, change roles, update profiles, reset passwords, and deactivate/reactivate accounts.
- **Audit trail** — every meaningful ticket action is recorded with actor, timestamp, and before/after context.
- **Responsive UI** — collapsible sidebar, mobile layout, notification bell, charts, tables, forms, and empty/loading/error states.
- **API documentation** — interactive Swagger UI via drf-spectacular at `/api/docs/`.

---

## Role capabilities

| Capability | Employee | Agent | Admin |
| --- | :---: | :---: | :---: |
| Register / log in | ✅ | ✅ | ✅ |
| Create tickets | ✅ | ✅ | ✅ |
| View tickets | Own only | Assigned + open queue | All |
| Comment on tickets | Own only | Assigned + open queue | All |
| Assign tickets | ❌ | ❌ | ✅ |
| Accept / progress work | ❌ | Assigned | ✅ |
| Resolve / close tickets | ❌ | Assigned | ✅ |
| Reopen tickets | Own resolved/closed | Assigned | ✅ |
| Change priority | ❌ | Assigned | ✅ |
| Employee dashboard | ✅ | ❌ | ❌ |
| Agent dashboard | ❌ | ✅ | ✅ |
| Admin dashboard / analytics | ❌ | ❌ | ✅ |
| User & agent management | ❌ | ❌ | ✅ |
| Audit history | ❌ | ❌ | ✅ |

---

## Tech stack

**Backend**

- Python 3.12+
- Django 6 + Django REST Framework
- PostgreSQL (local or Supabase); SQLite supported for local development
- Simple JWT (`djangorestframework-simplejwt`) with rotation + blacklist
- `drf-spectacular` for OpenAPI/Swagger
- `django-cors-headers`, `dj-database-url`, `python-decouple`, WhiteNoise, Gunicorn

**Frontend**

- React 19 + Vite
- JavaScript (no TypeScript)
- Tailwind CSS
- React Router DOM v7
- Axios with JWT refresh interceptor
- Recharts for analytics
- Lucide React icons

---

## Architecture

```
Browser (React SPA)
        │  Axios + Bearer JWT
        ▼
Django REST Framework API
        │
        ├── accounts      CustomUser, auth, RBAC, admin user/agent API, audit
        ├── tickets       Ticket, assignment, history, lifecycle endpoints
        ├── comments      TicketComment
        ├── notifications Notification
        └── dashboard     Employee/agent/admin stats & analytics
        │
        ▼
PostgreSQL / Supabase (SQLite fallback for local dev)
```

Design decisions worth noting:

- **Email is the username** — `CustomUser` uses a custom manager and email authentication.
- **Business rules live in serializers/views** — clients cannot bypass status transitions, assignment rules, or visibility.
- **Sequential human-readable IDs** — tickets are exposed as `TKT-1001`, not raw database IDs.
- **Audit is append-only** — `TicketHistory` records actions; admin audit surfaces across tickets.
- **No fabricated stats** — dashboards and analytics query the database on every request.

---

## Quick start

### Prerequisites

- Python 3.12 or newer
- Node.js 20 or newer
- PostgreSQL 14+ (optional — see the SQLite fallback below)

### 1. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env        # macOS/Linux: cp .env.example .env
```

Configure the database in `backend/.env`.

**Option A — local PostgreSQL (default):**

```env
DB_NAME=it_service_desk
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
```

Create the database first:

```bash
createdb it_service_desk
```

**Option B — Supabase / hosted PostgreSQL:**

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require
```

**Option C — SQLite (fastest local start, no database install):**

```env
DATABASE_URL=sqlite:///db.sqlite3
```

Then migrate, seed demo data, and run the server:

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000
```

- API root: `http://127.0.0.1:8000/api/`
- Swagger docs: `http://127.0.0.1:8000/api/docs/`
- Health check: `http://127.0.0.1:8000/api/health/`

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
copy .env.example .env        # macOS/Linux: cp .env.example .env
npm run dev
```

Open `http://127.0.0.1:5173`.

The Vite dev server proxies `/api` to `http://127.0.0.1:8000`, so you can leave `VITE_API_URL` empty during development.

### 3. Production build

```bash
cd frontend
npm run build
npm run preview
```

---

## Demo accounts

After running `python manage.py seed_demo`, the following accounts are available. All use the password **`DemoPass123!`**.

| Role | Email | Name | Department |
| --- | --- | --- | --- |
| Admin | `admin@helpdesk.local` | Avery Admin | IT Operations |
| Agent | `agent@helpdesk.local` | Morgan Agent | IT Support |
| Agent | `agent2@helpdesk.local` | Riley Technician | IT Support |
| Employee | `employee@helpdesk.local` | Jordan Employee | Finance |
| Employee | `employee2@helpdesk.local` | Casey Colleague | Sales |

The seed command creates six tickets in different states (open, assigned, in progress, pending, resolved) with comments, assignments, and history. It is idempotent, so it can be run again without duplicating demo data.

> Demo credentials are for local evaluation only. Never seed demo data in production.

---

## Environment variables

### Backend (`backend/.env`)

| Variable | Default | Description |
| --- | --- | --- |
| `SECRET_KEY` | unsafe dev key | Django secret; generate a strong value in production |
| `DEBUG` | `False` | Enable debug mode locally |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated allowed hostnames |
| `DATABASE_URL` | — | PostgreSQL/SQLite URL; takes precedence over `DB_*` |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | local defaults | Used when `DATABASE_URL` is unset |
| `DB_SSL_REQUIRE` | `not DEBUG` | Require SSL for PostgreSQL |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,...` | Frontend origins allowed by CORS |
| `CSRF_TRUSTED_ORIGINS` | `http://localhost:5173,...` | Trusted origins for CSRF |
| `ACCESS_TOKEN_MINUTES` | `60` | JWT access token lifetime |
| `REFRESH_TOKEN_DAYS` | `7` | JWT refresh token lifetime |
| `SECURE_SSL_REDIRECT` | `True` in production | Redirect HTTP to HTTPS |

### Frontend (`frontend/.env`)

| Variable | Default | Description |
| --- | --- | --- |
| `VITE_API_URL` | empty | API origin. Empty uses the Vite proxy in dev; set to the deployed API URL in production |
| `VITE_APP_NAME` | `HelpDesk Pro` | Display name in the UI |

---

## API reference

Base path: `/api/`. All endpoints except registration, login, token refresh, and health require `Authorization: Bearer <access_token>`.

### Authentication

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/auth/register/` | Register a new employee account |
| `POST` | `/auth/login/` | Obtain access + refresh tokens |
| `POST` | `/auth/token/` | Obtain tokens (JWT standard) |
| `POST` | `/auth/token/refresh/` | Refresh an access token |
| `GET` | `/auth/me/` | Current user profile |

### Tickets

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/tickets/` | List tickets (role-scoped). Supports `search`, `status`, `priority`, `category`, `assigned_to`, `ordering`, `page` |
| `POST` | `/tickets/` | Create a ticket |
| `GET` | `/tickets/{ticket_id}/` | Retrieve a ticket |
| `PATCH` | `/tickets/{ticket_id}/` | Update ticket fields (role-scoped, valid status transitions only) |
| `DELETE` | `/tickets/{ticket_id}/` | Delete a ticket (admin only) |
| `POST` | `/tickets/{ticket_id}/assign/` | Assign an agent (admin) |
| `POST` | `/tickets/{ticket_id}/accept/` | Accept an assigned ticket (agent) |
| `POST` | `/tickets/{ticket_id}/resolve/` | Resolve with resolution notes (agent/admin) |
| `POST` | `/tickets/{ticket_id}/close/` | Close a resolved ticket (agent/admin) |
| `POST` | `/tickets/{ticket_id}/reopen/` | Reopen a resolved/closed ticket |
| `GET` | `/tickets/{ticket_id}/history/` | Ticket audit trail |
| `GET` | `/tickets/{ticket_id}/comments/` | List comments |
| `POST` | `/tickets/{ticket_id}/comments/` | Add a comment |

### Dashboards & analytics

| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/dashboard/employee/` | Employee | Own ticket stats and recent activity |
| `GET` | `/dashboard/agent/` | Agent/Admin | Assigned workload and queue stats |
| `GET` | `/dashboard/admin/` | Admin | System-wide stats, user counts, workload |
| `GET` | `/admin/analytics/` | Admin | Charts: trends, status, priority, category, resolution rate |

### Administration

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` / `POST` | `/admin/users/` | List or create users |
| `GET` / `PATCH` | `/admin/users/{id}/` | Retrieve or update a user (role, password, deactivation) |
| `GET` | `/admin/agents/` | List agents/admins eligible for assignment |
| `GET` | `/admin/audit/` | Paginated audit history across tickets |

### Notifications & health

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/notifications/` | List notifications + unread count |
| `PATCH` | `/notifications/{id}/read/` | Mark one notification as read |
| `POST` | `/notifications/read-all/` | Mark all notifications as read |
| `GET` | `/health/` | Service health check |
| `GET` | `/schema/` | OpenAPI schema |
| `GET` | `/docs/` | Swagger UI |

Paginated list responses use the shape:

```json
{
  "count": 42,
  "next": "http://.../api/tickets/?page=2",
  "previous": null,
  "results": []
}
```

---

## Ticket workflow

```
                 ┌──────────── assign ────────────┐
                 ▼                                │
  open ──────► assigned ──────► in_progress ──► resolved ──► closed
    │              │                  │             │
    │              └──────► pending ◄─┘             │
    │                                              │
    └────────────── reopen ◄───────────────────────┘
```

Server-side transition rules:

- `open → assigned` (assignment by admin)
- `assigned → in_progress` (agent accepts)
- `assigned / in_progress → pending` (waiting on requester/vendor)
- `in_progress / pending → resolved` (resolution notes required)
- `resolved → closed`
- `resolved / closed → open` (reopen; increments `reopen_count`)

Invalid transitions return `400` with a descriptive error. Agents can only act on tickets assigned to them; employees can only act on their own tickets.

---

## Testing

### Backend test suite

```bash
cd backend
python manage.py test
```

Covers authentication, JWT flows, registration validation, RBAC, dashboard scoping, ticket creation and validation, assignment rules, status transitions, object-level visibility, comments, history, notifications, and user administration.

**Result: 44/44 tests passing.**

### API smoke test

Runs a real HTTP server against a temporary SQLite database, so your local `db.sqlite3` is never touched:

```bash
cd backend
python scripts/run_api_smoke.py
```

The suite performs 310 live checks across authentication (registration, login, token refresh, revocation), every role's permissions, ticket CRUD/validation/search/filtering/pagination, the full assign/reassign/accept/resolve/close/reopen lifecycle, comments and internal-note isolation, notifications, dashboards, admin user management, audit logs, CORS, and API docs.

**Result: 310/310 checks passing.**

To run the checks against an already-running seeded server instead, start it, then run `API_SMOKE_BASE_URL=http://127.0.0.1:8000 python scripts/api_smoke.py`.

### UI end-to-end test

With the backend and frontend dev servers running, and demo data seeded:

```bash
cd frontend
npm run test:e2e
```

The script launches installed Chrome/Chromium (set `CHROME_PATH` if it is not auto-detected), logs in as employee, agent, and admin, visits every major page, submits a comment, checks the mobile layout, and fails on console errors or failed network requests.

**Result: 20/20 assertions passing, 16 screenshots captured, 0 console errors, 0 failed network requests.**

Screenshots are stored in [`screenshots/`](screenshots).

---

## Deployment

### Backend — Render

The repository includes [`render.yaml`](render.yaml) for a Render Blueprint with a managed PostgreSQL database and a Python web service.

1. Push the repository to GitHub.
2. In Render, choose **New → Blueprint** and select the repository.
3. Render provisions the database and web service from `render.yaml`.
4. Set the required environment variables:

   ```env
   DJANGO_SETTINGS_MODULE=config.settings.production
   SECRET_KEY=<generated by Render>
   DEBUG=False
   ALLOWED_HOSTS=.onrender.com
   CORS_ALLOWED_ORIGINS=https://your-vercel-app.vercel.app
   CSRF_TRUSTED_ORIGINS=https://your-vercel-app.vercel.app
   DATABASE_URL=<from the Render database>
   ```

5. The build command runs migrations and `collectstatic` automatically.
6. Verify `https://<service>.onrender.com/api/health/` and `/api/docs/`.

To use **Supabase** instead of Render PostgreSQL, set `DATABASE_URL` to the Supabase connection string (include `?sslmode=require`) and remove/ignore the Render database binding.

### Frontend — Vercel

The repository includes [`frontend/vercel.json`](frontend/vercel.json) with SPA rewrites.

1. Import the repository in Vercel.
2. Set **Root Directory** to `frontend`.
3. Build command: `npm run build`; output directory: `dist`.
4. Add environment variables:

   ```env
   VITE_API_URL=https://<your-render-service>.onrender.com
   VITE_APP_NAME=HelpDesk Pro
   ```

5. Deploy, then add the Vercel domain to the backend's `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`.

### Production checklist

- [ ] `DEBUG=False`
- [ ] Strong, unique `SECRET_KEY`
- [ ] `ALLOWED_HOSTS` limited to real hostnames
- [ ] CORS/CSRF origins limited to the deployed frontend
- [ ] HTTPS enforced (default in `production.py`)
- [ ] Database backups enabled
- [ ] Demo seed data **not** loaded
- [ ] `python manage.py check --deploy` reviewed

---

## Security notes

- Passwords are hashed with Django's password hashers and validated with Django's configured validators.
- JWTs are short-lived; refresh tokens rotate and old tokens are blacklisted.
- Permission classes and queryset scoping enforce RBAC and object-level access in the API, independent of the UI.
- Employees cannot enumerate other employees' tickets; unauthorized object access returns `403`/`404`.
- Status transitions, assignment targets, and resolution requirements are validated server-side.
- CORS and CSRF origins are explicit allowlists.
- Secrets are read from environment variables; `.env` files are git-ignored.
- Admin accounts should be created through the admin API or Django admin — never hard-coded.

---

## Project structure

```
IT Service Desk & Ticket Management System/
├── backend/
│   ├── config/                 # Settings (base/development/production), URLs, pagination
│   ├── accounts/               # CustomUser, auth, RBAC, admin APIs, audit
│   ├── tickets/                # Ticket models, serializers, views, lifecycle
│   ├── comments/               # TicketComment API
│   ├── notifications/          # In-app notifications
│   ├── dashboard/              # Role dashboards + analytics
│   ├── scripts/                # Live API smoke test + isolated runner
│   ├── requirements.txt
│   └── manage.py
├── frontend/
│   ├── src/
│   │   ├── components/         # Reusable UI (badges, cards, charts, bell, modal...)
│   │   ├── context/            # Auth + notification state
│   │   ├── hooks/              # Data-fetching hooks
│   │   ├── layouts/            # App shell, sidebar, protected routes
│   │   ├── pages/              # Auth, dashboard, tickets, admin pages
│   │   ├── services/           # Axios client with JWT refresh
│   │   └── utils/              # Formatters and constants
│   ├── e2e/                    # Puppeteer UI smoke test
│   ├── vercel.json
│   └── package.json
├── screenshots/                # UI verification captures
├── render.yaml                 # Render Blueprint
└── README.md
```

---

## Troubleshooting

**Frontend cannot reach the API**

- Confirm the backend is running on `127.0.0.1:8000`.
- In development, leave `VITE_API_URL` empty so the Vite proxy is used.
- In production, set `VITE_API_URL` to the API origin and rebuild.

**CORS errors after deployment**

- Add the exact frontend origin (scheme + host, no trailing slash) to `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`, then redeploy the backend.

**Database connection errors**

- Verify `DATABASE_URL` or the `DB_*` variables.
- For Supabase, ensure `?sslmode=require` is present.
- For a quick local start, use `DATABASE_URL=sqlite:///db.sqlite3`.

**Windows paths containing `&`**

If `npm run dev` fails because the project path contains `&` or spaces, invoke Vite directly:

```powershell
node .\node_modules\vite\bin\vite.js --host 127.0.0.1 --port 5173
```

---

## License

Built as a complete reference implementation for IT service desk operations. Use and adapt it freely within your organization.
=======
# IT-Service-Desk-Ticket-Management-System
>>>>>>> 531ce8c13fc440728a3adc418ccadb22e0580c06
=======
# IT-Service-Desk-Ticket-Management-System
>>>>>>> dc65a650d1d447f3a8e47bc0269f77e6e73c8381
