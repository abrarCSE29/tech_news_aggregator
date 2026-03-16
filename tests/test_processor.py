"""Test AI processing functionality."""
import pytest
from datetime import datetime, timedelta

from agent.processor import is_recent_article
from db.models import Article


def test_is_recent_article():
    """Test checking if an article is recent."""
    # Recent article (within 24 hours)
    recent_article = Article(
        title="Recent Article",
        url="https://example.com/recent",
        source="Test",
        published_at=datetime.utcnow(),
        tags=["Test"],
        relevance_score=5,
    )

    # Old article (older than 24 hours)
    old_article = Article(
        title="Old Article",
        url="https://example.com/old",
        source="Test",
        published_at=datetime.utcnow() - timedelta(hours=48),
        tags=["Test"],
        relevance_score=5,
    )

    assert is_recent_article(recent_article, hours=24) is True
    assert is_recent_article(old_article, hours=24) is False


def test_is_recent_article_no_date():
    """Test checking article with no published date."""
    article = Article(
        title="No Date Article",
        url="https://example.com/nodate",
        source="Test",
        published_at=None,
        tags=["Test"],
        relevance_score=5,
    )

    assert is_recent_article(article, hours=24) is False


def test_get_llm_config():
    """Test that get_llm requires API key."""
    from agent.processor import get_llm
    from config import settings
    
    # Save original value
    original_key = settings.GOOGLE_API_KEY
    
    try:
        # Test with no API key
        settings.GOOGLE_API_KEY = None
        with pytest.raises(ValueError, match="GOOGLE_API_KEY is required"):
            get_llm()
        
        # Test with API key
        settings.GOOGLE_API_KEY = "test-key"
        llm = get_llm()
        assert llm is not None
    finally:
        # Restore original value
        settings.GOOGLE_API_KEY = original_key
