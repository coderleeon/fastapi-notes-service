# Notes API

A production-grade multi-user Notes REST API — Internship Assignment Submission by **Leeon** (`leeon.01.lj@gmail.com`).

---

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Tech Stack](#tech-stack)
3. [Project Structure](#project-structure)
4. [Quick Start (Docker)](#quick-start-docker)
5. [Local Development](#local-development)
6. [API Endpoints](#api-endpoints)
7. [Extra Features](#extra-features)
8. [Security Design](#security-design)
9. [Running Tests](#running-tests)
10. [Deployment — Render.com](#deployment--rendercom)
11. [curl Examples](#curl-examples)
12. [Architecture Decisions & Tradeoffs](#architecture-decisions--tradeoffs)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                       FastAPI App                        │
│                                                         │
│  ┌───────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │ Middleware │  │   Routers    │  │  Exception      │  │
│  │ (logging, │  │  (auth,      │  │  Handlers       │  │
│  │  slowapi) │  │  notes,about)│  │                 │  │
│  └───────────┘  └──────┬───────┘  └─────────────────┘  │
│                        │                                 │
│               ┌────────▼────────┐                       │
│               │  Dependencies   │  (get_db, get_current_user)
│               └────────┬────────┘                       │
│                        │                                 │
│               ┌────────▼────────┐                       │
│               │    Services     │  (AuthService, NoteService)
│               └────────┬────────┘                       │
│                        │                                 │
│               ┌────────▼────────┐                       │
│               │  Repositories   │  (UserRepo, NoteRepo) │
│               └────────┬────────┘                       │
│                        │                                 │
│               ┌────────▼────────┐                       │
│               │  SQLAlchemy ORM │  (async, asyncpg)     │
│               └────────┬────────┘                       │
└────────────────────────┼────────────────────────────────┘
                         │
                ┌────────▼────────┐
                │   PostgreSQL 15  │
                │  (Users, Notes,  │
                │  SharedNotes)    │
                └─────────────────┘
```

### Layer Responsibilities

| Layer | Responsibility |
|---|---|
| **Routers** | HTTP parsing, validation, response status codes |
| **Dependencies** | Session injection, JWT extraction & user resolution |
| **Services** | Business logic, permission checks, transaction control |
| **Repositories** | SQL queries, DB mutations (flush only — no commit) |
| **Models** | Table definitions, relationships |
| **Schemas** | Pydantic input/output contracts |

---

## Tech Stack

| Component | Technology | Version |
|---|---|---|
| Framework | FastAPI | 0.111 |
| ASGI Server | Uvicorn | 0.29 |
| ORM | SQLAlchemy async | 2.0 |
| DB Driver | asyncpg | 0.29 |
| Migrations | Alembic | 1.13 |
| Auth | python-jose (JWT) + passlib (bcrypt) | — |
| Validation | Pydantic v2 | 2.7 |
| Rate Limiting | slowapi | 0.1.9 |
| Testing | pytest + pytest-asyncio + httpx | — |
| Database | PostgreSQL | 15 |
| Containers | Docker + docker-compose | — |

---

## Project Structure

```
app/
├── main.py                    # App factory (FastAPI instance)
├── api/
│   ├── deps.py                # get_db, get_current_user dependencies
│   └── v1/
│       ├── router.py          # Aggregate all v1 routers
│       ├── auth.py            # POST /register, POST /login
│       ├── notes.py           # Full notes CRUD + share + search
│       └── about.py           # GET /about
├── core/
│   ├── config.py              # pydantic-settings (reads .env)
│   ├── security.py            # JWT create/decode + bcrypt
│   └── exceptions.py          # Typed exception hierarchy
├── db/
│   └── session.py             # Async engine + session factory
├── models/
│   ├── base.py                # DeclarativeBase + Mixins
│   ├── user.py                # User model
│   ├── note.py                # Note model (soft delete)
│   └── shared_note.py         # SharedNote + Permission enum
├── schemas/
│   ├── user.py                # UserCreate, UserRead, TokenResponse
│   └── note.py                # NoteCreate, NoteUpdate, NoteRead, etc.
├── repositories/
│   ├── base.py                # Generic async CRUD base
│   ├── user_repo.py           # UserRepository
│   └── note_repo.py           # NoteRepository (FTS, share, soft-delete)
├── services/
│   ├── auth_service.py        # Registration + login logic
│   └── note_service.py        # CRUD + permission enforcement
├── middleware/
│   └── logging_middleware.py  # Request/response timing logger
└── utils/
    └── pagination.py          # Pagination math helpers

alembic/                       # DB migrations
tests/                         # pytest test suite
docker-compose.yml
Dockerfile
requirements.txt
.env.example
```

---

## Quick Start (Docker)

### Prerequisites
- Docker Desktop installed and running

### Steps

```bash
# 1. Clone / navigate to project
cd c:\GIT_projects\Fi

# 2. Start everything (DB + migrations + API)
docker-compose up --build

# 3. API is now running at:
#    http://localhost:8000
#    Swagger docs: http://localhost:8000/docs
#    ReDoc:        http://localhost:8000/redoc
```

The docker-compose setup:
1. Starts PostgreSQL 15 (waits for health check)
2. Runs Alembic migrations automatically
3. Starts the FastAPI app on port 8000

---

## Local Development

```bash
# 1. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment
copy .env.example .env
# Edit .env with your PostgreSQL connection string

# 4. Run migrations
alembic upgrade head

# 5. Start the development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## API Endpoints

### Authentication (rate-limited: 5 req/min per IP)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/v1/auth/register` | — | Register new user |
| POST | `/api/v1/auth/login` | — | Login, receive JWT |

### Notes

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/v1/notes` | ✅ | List all visible notes (paginated) |
| POST | `/api/v1/notes` | ✅ | Create a new note |
| GET | `/api/v1/notes/search?q=` | ✅ | Full-text search |
| GET | `/api/v1/notes/{id}` | ✅ | Get note by ID |
| PUT | `/api/v1/notes/{id}` | ✅ | Update note (partial) |
| DELETE | `/api/v1/notes/{id}` | ✅ | Soft-delete note |
| POST | `/api/v1/notes/{id}/share` | ✅ | Share note with user |

### Meta

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/about` | — | Owner info + features |
| GET | `/api/v1/about` | — | Same |
| GET | `/health` | — | Health check |
| GET | `/openapi.json` | — | OpenAPI spec |
| GET | `/docs` | — | Swagger UI |

---

## Extra Features

### 1. Full-Text Search
```
GET /api/v1/notes/search?q=meeting notes&page=1&page_size=10
```
- Powered by PostgreSQL `plainto_tsquery('english', ...)` + `to_tsvector`
- Searches both `title` and `content`
- Case-insensitive, stemmed (e.g. "running" matches "run")
- GIN index on the tsvector expression for fast lookup
- Results ranked by relevance (`ts_rank`)
- Only returns notes visible to the authenticated user

### 2. Soft Delete
- `DELETE /api/v1/notes/{id}` sets `deleted_at = NOW()` — does NOT remove the row
- All GET/search queries filter `WHERE deleted_at IS NULL`
- Data is fully recoverable from DB if needed
- Compound index `(owner_id, deleted_at)` keeps queries fast

### 3. Rate Limiting
- `POST /auth/register` and `POST /auth/login` are limited to **5 requests/minute per IP**
- Implemented with `slowapi` (Starlette-compatible)
- Returns HTTP 429 with a clear error message on breach

### 4. Note Sharing with Permissions
- **read**: can view, list, search — cannot edit or delete
- **write**: can view + edit content — cannot delete or re-share
- Only the **owner** can delete or share a note
- Sharing with the same user again updates their permission (upsert)

---

## Security Design

| Concern | Approach |
|---|---|
| Password storage | bcrypt via passlib (cost=12) |
| JWT algorithm | HS256, 60-min expiry |
| Email enumeration | Same 401 for wrong email or wrong password |
| UUID PKs | Non-enumerable, random |
| SQL injection | SQLAlchemy parameterized queries |
| Sensitive data | `hashed_password` never appears in response schemas |
| Auth | HTTPBearer — `Authorization: Bearer <token>` header |
| CORS | Configurable via `ALLOWED_ORIGINS` env var |

---

## Running Tests

```bash
# Install test dependencies (included in requirements.txt)
pip install -r requirements.txt

# Run all tests
pytest tests/ -v

# With coverage report
pytest tests/ -v --cov=app --cov-report=term-missing

# Run specific test file
pytest tests/test_auth.py -v
pytest tests/test_permissions.py -v
```

Tests use an **in-memory SQLite** database — no PostgreSQL needed for the test suite.

---

## Deployment — Render.com

### Option A: Web Service + Managed PostgreSQL (Recommended)

1. **Push to GitHub**
   ```bash
   git init && git add . && git commit -m "initial"
   git remote add origin https://github.com/your-user/notes-api.git
   git push -u origin main
   ```

2. **Create a PostgreSQL database on Render**
   - Dashboard → New → PostgreSQL
   - Copy the **Internal Database URL**

3. **Create a Web Service on Render**
   - New → Web Service → Connect your GitHub repo
   - Runtime: Docker
   - Build command: *(auto from Dockerfile)*
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

4. **Set Environment Variables in Render**
   ```
   DATABASE_URL=<your-render-internal-db-url (replace postgresql:// with postgresql+asyncpg://)>
   SECRET_KEY=<openssl rand -hex 32>
   ENVIRONMENT=production
   DEBUG=false
   ACCESS_TOKEN_EXPIRE_MINUTES=60
   RATE_LIMIT_AUTH=5/minute
   OWNER_NAME=Leeon
   OWNER_EMAIL=leeon.01.lj@gmail.com
   ```

5. **Run Migrations** (Render shell or as a one-off job)
   ```bash
   alembic upgrade head
   ```

### Option B: render.yaml (Infrastructure as Code)

```yaml
# render.yaml
services:
  - type: web
    name: notes-api
    env: docker
    plan: free
    envVars:
      - key: DATABASE_URL
        fromDatabase:
          name: notes-db
          property: connectionString
      - key: SECRET_KEY
        generateValue: true
      - key: ENVIRONMENT
        value: production

databases:
  - name: notes-db
    databaseName: notesdb
    plan: free
```

---

## curl Examples

```bash
# ── Set base URL ─────────────────────────────────────────────────────────────
BASE=http://localhost:8000/api/v1

# ── Register ──────────────────────────────────────────────────────────────────
curl -X POST "$BASE/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email":"leeon@example.com","password":"SecurePass123!","full_name":"Leeon"}'

# ── Login (save token) ────────────────────────────────────────────────────────
TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"leeon@example.com","password":"SecurePass123!"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# ── Create a note ─────────────────────────────────────────────────────────────
NOTE=$(curl -s -X POST "$BASE/notes" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Meeting Notes","content":"Discuss FastAPI deployment","is_pinned":false}')
NOTE_ID=$(echo $NOTE | python -c "import sys,json; print(json.load(sys.stdin)['id'])")

# ── List notes ────────────────────────────────────────────────────────────────
curl "$BASE/notes?page=1&page_size=10" \
  -H "Authorization: Bearer $TOKEN"

# ── Get specific note ─────────────────────────────────────────────────────────
curl "$BASE/notes/$NOTE_ID" \
  -H "Authorization: Bearer $TOKEN"

# ── Update note ───────────────────────────────────────────────────────────────
curl -X PUT "$BASE/notes/$NOTE_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Updated Meeting Notes","is_pinned":true}'

# ── Full-text search ──────────────────────────────────────────────────────────
curl "$BASE/notes/search?q=fastapi+deployment&page=1&page_size=10" \
  -H "Authorization: Bearer $TOKEN"

# ── Share note ────────────────────────────────────────────────────────────────
curl -X POST "$BASE/notes/$NOTE_ID/share" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email":"friend@example.com","permission":"read"}'

# ── Delete note (soft) ────────────────────────────────────────────────────────
curl -X DELETE "$BASE/notes/$NOTE_ID" \
  -H "Authorization: Bearer $TOKEN"

# ── About ─────────────────────────────────────────────────────────────────────
curl http://localhost:8000/about

# ── Health ────────────────────────────────────────────────────────────────────
curl http://localhost:8000/health
```

---

## Architecture Decisions & Tradeoffs

### ✅ Async SQLAlchemy (asyncpg driver)
**Why**: FastAPI is async-first. Using `asyncpg` over `psycopg2` avoids blocking the event loop under load.  
**Tradeoff**: Alembic requires special async setup (`asyncio.run()` in env.py). More complex than sync SQLAlchemy.

### ✅ Repository Pattern
**Why**: Decouples DB queries from business logic. Makes services testable by mocking repositories. Clear ownership of SQL.  
**Tradeoff**: More files. For very small apps, it's overkill — but justified here for interview-readiness.

### ✅ PostgreSQL Full-Text Search (not Elasticsearch)
**Why**: For this scale, PostgreSQL `tsvector` with a GIN index is fast and requires zero extra infrastructure.  
**Tradeoff**: Limited compared to Elasticsearch (no fuzzy matching, no ML ranking). For production scale, Elasticsearch or pg_trgm would be considered.

### ✅ Soft Delete via `deleted_at`
**Why**: Data loss is irreversible. Soft delete gives an audit trail and allows easy undo. Common in production apps.  
**Tradeoff**: Queries need explicit `WHERE deleted_at IS NULL`. Mitigated by the compound index.

### ✅ Service Layer Controls Transactions
**Why**: Services call `commit()`, repositories only `flush()`. This means the service owns atomicity — critical for operations that touch multiple tables.  
**Tradeoff**: Developers must remember not to commit in repos.

### ✅ Same 401 for Wrong Email and Wrong Password
**Why**: Returning "User not found" vs "Wrong password" separately enables email enumeration attacks.  
**Tradeoff**: Slightly less helpful error messages for legitimate users.

### ✅ UUIDs as Primary Keys
**Why**: Non-enumerable (can't guess `id=5`), safe to expose in URLs, works well in distributed systems.  
**Tradeoff**: Larger than integer PKs. Index fragmentation can be higher, mitigated by `gen_random_uuid()`.
