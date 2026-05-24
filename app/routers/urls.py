import math
import random
import string
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.cache import cache
from app.config import settings
from app.database import get_db
from app.models import ShortURL
from app.schemas import URLCreate, URLResponse, URLAnalytics, PaginatedURLs

router = APIRouter(prefix="/urls", tags=["URLs"])
limiter = Limiter(key_func=get_remote_address)


def _generate_code(length: int = 6) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(random.choices(alphabet, k=length))


def _record_click(code: str, db_url: str) -> None:
    """Background task: persist click count without blocking the redirect."""
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        url = db.query(ShortURL).filter(ShortURL.code == code).first()
        if url:
            url.clicks += 1
            url.last_clicked_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()


@router.post("/", response_model=URLResponse, status_code=201)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
def create_short_url(request: Request, payload: URLCreate, db: Session = Depends(get_db)):
    original = str(payload.url).rstrip("/")

    if payload.custom_code:
        if db.query(ShortURL).filter(ShortURL.code == payload.custom_code).first():
            raise HTTPException(status_code=409, detail="Custom code already taken")
        code = payload.custom_code
    else:
        for _ in range(5):
            code = _generate_code()
            if not db.query(ShortURL).filter(ShortURL.code == code).first():
                break
        else:
            raise HTTPException(status_code=500, detail="Could not generate unique code")

    url = ShortURL(code=code, original_url=original, title=payload.title)
    db.add(url)
    db.commit()
    db.refresh(url)

    return {**url.__dict__, "short_url": f"{settings.base_url}/{url.code}"}


@router.get("/", response_model=PaginatedURLs)
def list_urls(page: int = 1, limit: int = 20, db: Session = Depends(get_db)):
    if page < 1:
        page = 1
    limit = min(limit, 100)
    offset = (page - 1) * limit

    total = db.query(func.count(ShortURL.id)).scalar()
    items = db.query(ShortURL).order_by(ShortURL.created_at.desc()).offset(offset).limit(limit).all()

    return PaginatedURLs(
        items=[{**u.__dict__, "short_url": f"{settings.base_url}/{u.code}"} for u in items],
        total=total,
        page=page,
        limit=limit,
        pages=math.ceil(total / limit) if total else 0,
    )


@router.get("/{code}/analytics", response_model=URLAnalytics)
def get_analytics(code: str, db: Session = Depends(get_db)):
    url = db.query(ShortURL).filter(ShortURL.code == code).first()
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return {**url.__dict__, "short_url": f"{settings.base_url}/{url.code}"}


@router.delete("/{code}", status_code=204)
def delete_url(code: str, db: Session = Depends(get_db)):
    url = db.query(ShortURL).filter(ShortURL.code == code).first()
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")
    cache.delete(code)
    db.delete(url)
    db.commit()


@router.get("/{code}/redirect")
def get_redirect_target(code: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Returns the target URL (used by the redirect route in main.py)."""
    cached = cache.get(code)
    if cached:
        background_tasks.add_task(_record_click, code, "")
        return {"url": cached}

    url = db.query(ShortURL).filter(ShortURL.code == code).first()
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")

    cache.set(code, url.original_url)
    background_tasks.add_task(_record_click, code, "")
    return {"url": url.original_url}
