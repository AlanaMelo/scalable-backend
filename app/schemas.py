from datetime import datetime
from pydantic import BaseModel, HttpUrl, Field


class URLCreate(BaseModel):
    url: HttpUrl
    title: str | None = Field(None, max_length=255)
    custom_code: str | None = Field(None, min_length=3, max_length=10, pattern=r"^[a-zA-Z0-9_-]+$")


class URLResponse(BaseModel):
    code: str
    original_url: str
    short_url: str
    title: str | None
    clicks: int
    created_at: datetime

    model_config = {"from_attributes": True}


class URLAnalytics(URLResponse):
    last_clicked_at: datetime | None


class PaginatedURLs(BaseModel):
    items: list[URLResponse]
    total: int
    page: int
    limit: int
    pages: int


class StatsResponse(BaseModel):
    total_urls: int
    total_clicks: int
    top_urls: list[URLResponse]


class HealthResponse(BaseModel):
    status: str
    database: str
    cache_entries: int
    version: str = "1.0.0"
