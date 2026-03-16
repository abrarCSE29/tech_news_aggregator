"""Test API endpoints for the Tech News Aggregator."""
import pytest
from sqlalchemy.orm import Session
from datetime import datetime

from db.models import Article, RSSSource
from api.schemas import ArticleCreate


def test_root_endpoint(client):
    """Test root endpoint returns correct response."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "Tech News Aggregator" in data["message"]
    assert data["version"] == "1.0.0"


def test_health_check(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_get_articles_empty(client):
    """Test getting articles when database is empty."""
    response = client.get("/api/v1/articles")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["page"] == 1
    assert data["limit"] == 20
    assert data["articles"] == []


def test_get_articles_with_data(client, db_session, sample_article_data):
    """Test getting articles with data in database."""
    # Add sample article to database
    article = Article(**sample_article_data)
    db_session.add(article)
    db_session.commit()

    response = client.get("/api/v1/articles")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["articles"]) == 1
    assert data["articles"][0]["title"] == sample_article_data["title"]
    assert data["articles"][0]["url"] == sample_article_data["url"]


def test_get_articles_pagination(client, db_session):
    """Test article pagination."""
    # Add multiple articles to database
    published_at = datetime.fromisoformat("2026-03-15T10:00:00")
    for i in range(25):
        article = Article(
            title=f"Article {i}",
            url=f"https://example.com/article/{i}",
            source="Test Source",
            published_at=published_at,
            tags=["Test"],
            relevance_score=5,
        )
        db_session.add(article)
    db_session.commit()

    # Test first page
    response = client.get("/api/v1/articles?page=1&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 25
    assert data["page"] == 1
    assert data["limit"] == 10
    assert len(data["articles"]) == 10

    # Test second page
    response = client.get("/api/v1/articles?page=2&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 2
    assert len(data["articles"]) == 10

    # Test third page (should have 5 articles)
    response = client.get("/api/v1/articles?page=3&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 3
    assert len(data["articles"]) == 5


def test_get_articles_by_tag(client, db_session):
    """Test filtering articles by tag."""
    # Add articles with different tags
    published_at = datetime.fromisoformat("2026-03-15T10:00:00")
    articles = [
        Article(
            title="AI Article",
            url="https://example.com/ai",
            source="Test",
            published_at=published_at,
            tags=["AI", "Technology"],
            relevance_score=8,
        ),
        Article(
            title="Security Article",
            url="https://example.com/security",
            source="Test",
            published_at=published_at,
            tags=["Security", "Technology"],
            relevance_score=7,
        ),
    ]
    db_session.add_all(articles)
    db_session.commit()

    # Filter by AI tag
    response = client.get("/api/v1/articles?tag=AI")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["articles"][0]["title"] == "AI Article"


def test_get_article_by_id(client, db_session, sample_article_data):
    """Test getting a single article by ID."""
    # Add article to database
    article = Article(**sample_article_data)
    db_session.add(article)
    db_session.commit()

    response = client.get(f"/api/v1/articles/{article.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == article.id
    assert data["title"] == sample_article_data["title"]
    assert data["raw_content"] == sample_article_data["raw_content"]


def test_get_article_not_found(client):
    """Test getting a non-existent article."""
    response = client.get("/api/v1/articles/99999")
    assert response.status_code == 404
    data = response.json()
    assert "not found" in data["detail"].lower()


def test_get_articles_sorted_by_relevance(client, db_session):
    """Test sorting articles by relevance."""
    # Add articles with different relevance scores
    published_at = datetime.fromisoformat("2026-03-15T10:00:00")
    articles = [
        Article(
            title="High Relevance",
            url="https://example.com/high",
            source="Test",
            published_at=published_at,
            tags=["Test"],
            relevance_score=10,
        ),
        Article(
            title="Medium Relevance",
            url="https://example.com/medium",
            source="Test",
            published_at=published_at,
            tags=["Test"],
            relevance_score=5,
        ),
        Article(
            title="Low Relevance",
            url="https://example.com/low",
            source="Test",
            published_at=published_at,
            tags=["Test"],
            relevance_score=1,
        ),
    ]
    db_session.add_all(articles)
    db_session.commit()

    # Sort by relevance
    response = client.get("/api/v1/articles?sort=relevance")
    assert response.status_code == 200
    data = response.json()
    assert len(data["articles"]) == 3
    assert data["articles"][0]["title"] == "High Relevance"
    assert data["articles"][1]["title"] == "Medium Relevance"
    assert data["articles"][2]["title"] == "Low Relevance"
