import threading

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.responses import RedirectResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app.cache import cache
from app.database import Base, engine, get_db
from app.models import ShortURL
from app.routers import urls, stats, health
from app.routers.urls import _record_click

Base.metadata.create_all(bind=engine)

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Scalable URL Shortener API",
    description=(
        "Production-ready URL shortener demonstrating scalable backend patterns: "
        "in-memory caching with TTL, rate limiting, async background tasks, "
        "pagination, and health checks. Swap SQLite → PostgreSQL and cache → Redis "
        "with zero business logic changes."
    ),
    version="1.0.0",
    contact={"name": "Alana Melo", "url": "https://github.com/AlanaMelo"},
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.include_router(urls.router)
app.include_router(stats.router)
app.include_router(health.router)


@app.get("/{code}", tags=["Redirect"], summary="Redirect to original URL")
def redirect(code: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Core scalability hotspot: checks TTL cache before hitting DB.
    Click tracking runs in a background thread so the redirect is instant.
    """
    cached = cache.get(code)
    if cached:
        background_tasks.add_task(threading.Thread(target=_record_click, args=(code, ""), daemon=True).start)
        return RedirectResponse(url=cached, status_code=302)

    url = db.query(ShortURL).filter(ShortURL.code == code).first()
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")

    cache.set(code, url.original_url)
    background_tasks.add_task(threading.Thread(target=_record_click, args=(code, ""), daemon=True).start)
    return RedirectResponse(url=url.original_url, status_code=302)