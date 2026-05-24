from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import ShortURL
from app.schemas import StatsResponse, URLResponse

router = APIRouter(tags=["Stats"])


@router.get("/stats", response_model=StatsResponse)
def get_stats(db: Session = Depends(get_db)):
    total_urls = db.query(func.count(ShortURL.id)).scalar()
    total_clicks = db.query(func.sum(ShortURL.clicks)).scalar() or 0
    top = db.query(ShortURL).order_by(ShortURL.clicks.desc()).limit(5).all()

    return StatsResponse(
        total_urls=total_urls,
        total_clicks=total_clicks,
        top_urls=[{**u.__dict__, "short_url": f"{settings.base_url}/{u.code}"} for u in top],
    )
