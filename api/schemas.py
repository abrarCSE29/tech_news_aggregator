"""Pydantic schemas for API requests and responses."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ArticleBase(BaseModel):
    """Base article schema."""

    title: str
    url: str
    source: Optional[str] = None
    published_at: Optional[datetime] = None
    raw_content: Optional[str] = None
    tags: Optional[List[str]] = None
    relevance_score: Optional[int] = Field(None, ge=1, le=10)


class ArticleCreate(ArticleBase):
    """Schema for creating a new article."""

    pass


class ArticleResponse(ArticleBase):
    """Schema for article response (excludes raw_content)."""

    id: int
    created_at: datetime

    class Config:
        """Pydantic config for ORM mode."""

        from_attributes = True


class ArticleDetailResponse(ArticleResponse):
    """Schema for detailed article response (includes raw_content)."""

    raw_content: Optional[str] = None


class ArticleListResponse(BaseModel):
    """Schema for paginated article list response."""

    total: int
    page: int
    limit: int
    articles: List[ArticleResponse]


class RSSSourceBase(BaseModel):
    """Base RSS source schema."""

    name: str
    url: str
    is_active: bool = True


class RSSSourceCreate(RSSSourceBase):
    """Schema for creating a new RSS source."""

    pass


class RSSSourceResponse(RSSSourceBase):
    """Schema for RSS source response."""

    id: int
    last_fetched_at: Optional[datetime] = None

    class Config:
        """Pydantic config for ORM mode."""

        from_attributes = True


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    timestamp: datetime
