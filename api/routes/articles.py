"""API routes for articles."""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session

from api.schemas import ArticleListResponse, ArticleResponse, ArticleDetailResponse
from db.models import Article
from db.session import get_db

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/articles", response_model=ArticleListResponse)
async def get_articles(
    tag: Optional[str] = Query(None, description="Filter by tag"),
    sort: Optional[str] = Query("date", description="Sort by 'date' or 'relevance'"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db),
):
    """
    Get paginated list of articles.

    Args:
        tag: Filter articles by tag
        sort: Sort order ('date' or 'relevance')
        page: Page number
        limit: Items per page
        db: Database session

    Returns:
        Paginated list of articles
    """
    try:
        # Build base query
        query = select(Article)

        # Apply tag filter
        if tag:
            # Tags are stored as JSON arrays like ["tag1", "tag2"]
            # Search for the tag in the JSON string
            # Handle partial matches for tags with slashes/spaces
            query = query.where(text(f"articles.tags LIKE :tag_pattern")).params(
                tag_pattern=f"%{tag}%"
            )

        # Apply sorting
        if sort == "relevance":
            query = query.order_by(Article.relevance_score.desc())
        else:
            query = query.order_by(Article.published_at.desc())

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = db.execute(count_query).scalar_one()

        # Apply pagination
        offset = (page - 1) * limit
        query = query.offset(offset).limit(limit)

        # Execute query
        articles = db.execute(query).scalars().all()

        return ArticleListResponse(
            total=total,
            page=page,
            limit=limit,
            articles=articles,
        )

    except Exception as e:
        logger.error(f"Error fetching articles: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/articles/{article_id}", response_model=ArticleDetailResponse)
async def get_article(
    article_id: int,
    db: Session = Depends(get_db),
):
    """
    Get a single article by ID.

    Args:
        article_id: Article ID
        db: Database session

    Returns:
        Article details
    """
    article = db.get(Article, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return article
