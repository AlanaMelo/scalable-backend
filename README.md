# Scalable Backend Systems — URL Shortener API

A production-ready REST API demonstrating scalable backend engineering patterns: **TTL caching**, **rate limiting**, **async background tasks**, **pagination**, and **health checks** — built with FastAPI and Python.

The architecture is intentionally designed to scale: swap SQLite → PostgreSQL and the in-memory cache → Redis with zero business logic changes.

---

## Scalability Patterns Demonstrated

| Pattern | Implementation | Why It Matters |
|---|---|---|
| **Caching with TTL** | Thread-safe in-memory cache (Redis-ready interface) | Eliminates DB reads on hot redirect paths |
| **Rate Limiting** | `slowapi` — 20 req/min per IP on write endpoints | Protects against abuse and DB saturation |
| **Background Tasks** | Click counting offloaded to a daemon thread | Redirect response time is never blocked by writes |
| **Pagination** | `page` + `limit` query params, returns total/pages | Prevents unbounded queries as data grows |
| **Health Check** | `/health` with DB probe + cache stats | Required for load balancers and k8s readiness probes |
| **Config via env vars** | `pydantic-settings` | 12-factor app — no code changes between environments |
| **Layered architecture** | Router → Service → DB/Cache | Each concern is independently testable and replaceable |

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/urls/` | Create a short URL (rate limited) |
| `GET` | `/urls/` | List all URLs with pagination |
| `GET` | `/urls/{code}/analytics` | Click analytics for a specific URL |
| `DELETE` | `/urls/{code}` | Delete a short URL |
| `GET` | `/{code}` | Redirect to original URL (cached) |
| `GET` | `/stats` | Global stats: total URLs, clicks, top 5 |
| `GET` | `/health` | Health check with DB and cache status |

Interactive docs at **`/docs`** (Swagger UI) and **`/redoc`**.

---

## Getting Started

### Option 1 — Docker (recommended)

```bash
git clone https://github.com/AlanaMelo/scalable-backend
cd scalable-backend
docker-compose up --build
```

### Option 2 — Local

```bash
git clone https://github.com/AlanaMelo/scalable-backend
cd scalable-backend
python -m venv venv && venv\Scripts\activate   # Windows
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Open [http://localhost:8000/docs](http://localhost:8000/docs).

---

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

10 tests covering: URL creation, custom codes, duplicate detection, pagination, analytics, delete, redirect, health, and stats.

---

## Scaling to Production

To move from this demo to a production deployment:

1. **Database**: Change `DATABASE_URL` to `postgresql://user:pass@host/db` — SQLAlchemy handles the rest.
2. **Cache**: Replace `app/cache.py` with a Redis client implementing the same `.get()` / `.set()` / `.delete()` interface.
3. **Background tasks**: Replace daemon threads with Celery + Redis broker.
4. **Horizontal scaling**: The stateless API layer scales behind a load balancer; the cache layer becomes Redis Cluster.

---

## Project Structure

```
scalable-backend/
├── app/
│   ├── main.py          # FastAPI app, redirect endpoint
│   ├── config.py        # Env-based configuration
│   ├── database.py      # SQLAlchemy engine & session
│   ├── models.py        # ORM models
│   ├── schemas.py       # Pydantic request/response schemas
│   ├── cache.py         # TTL cache (Redis-ready interface)
│   └── routers/
│       ├── urls.py      # CRUD + rate limiting
│       ├── stats.py     # Global statistics
│       └── health.py    # Health check
├── tests/
│   └── test_urls.py     # Integration tests
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## Tech Stack

- **Framework**: FastAPI + Uvicorn
- **ORM**: SQLAlchemy 2.0
- **Validation**: Pydantic v2
- **Rate Limiting**: slowapi
- **Testing**: pytest + httpx
- **Containerization**: Docker + Docker Compose
- **Language**: Python 3.12

## Author

Alana Melo — [GitHub](https://github.com/AlanaMelo)
