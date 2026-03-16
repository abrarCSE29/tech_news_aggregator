"""Test RSS fetcher functionality."""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime

from agent.fetcher import normalize_entry, fetch_rss_feed, deduplicate_articles
from db.models import Article


class MockEntry:
    """Simple mock entry class for feedparser."""
    def __init__(self):
        self.title = "Test Article"
        self.link = "https://example.com/article/1"
        self.published_parsed = datetime(2026, 3, 15, 10, 0, 0)
        self.summary = "This is a test article summary."
        self.content = [{"value": "Full content"}]
    
    def get(self, key, default=None):
        """Mock dict-like get method."""
        return getattr(self, key, default)


def test_normalize_entry():
    """Test normalizing a feedparser entry to an Article object."""
    mock_entry = MockEntry()

    article = normalize_entry(mock_entry, "Test Source")

    assert article.title == "Test Article"
    assert article.url == "https://example.com/article/1"
    assert article.source == "Test Source"
    assert article.published_at == datetime(2026, 3, 15, 10, 0, 0)
    assert article.raw_content == "Full content"
    assert article.tags == []
    assert article.relevance_score == 0


class MockEntryNoContent:
    """Mock entry without content field."""
    def __init__(self):
        self.title = "Test Article"
        self.link = "https://example.com/article/1"
        self.published_parsed = datetime(2026, 3, 15, 10, 0, 0)
        self.summary = "This is a test article summary."
    
    def get(self, key, default=None):
        return getattr(self, key, default)


def test_normalize_entry_without_content():
    """Test normalizing entry without content field."""
    mock_entry = MockEntryNoContent()

    article = normalize_entry(mock_entry, "Test Source")

    assert article.raw_content == "This is a test article summary."


class MockEntryMissingFields:
    """Mock entry with missing fields."""
    def __init__(self):
        self.title = "Test Article"
        self.published_parsed = None
    
    def get(self, key, default=None):
        return getattr(self, key, default)


def test_normalize_entry_missing_fields():
    """Test normalizing entry with missing fields."""
    mock_entry = MockEntryMissingFields()

    article = normalize_entry(mock_entry, "Test Source")

    assert article.title == "Test Article"
    assert article.url.startswith("missing-")
    assert article.published_at is None


@patch('agent.fetcher.feedparser.parse')
def test_fetch_rss_feed(mock_parse):
    """Test fetching RSS feed."""
    # Mock feedparser response
    mock_feed = MagicMock()
    mock_feed.bozo = False
    mock_feed.entries = [
        MagicMock(title="Article 1", link="https://example.com/1"),
        MagicMock(title="Article 2", link="https://example.com/2"),
    ]
    mock_parse.return_value = mock_feed

    entries = fetch_rss_feed("https://example.com/feed.xml")

    assert len(entries) == 2
    mock_parse.assert_called_once_with("https://example.com/feed.xml")


@patch('agent.fetcher.feedparser.parse')
def test_fetch_rss_feed_empty(mock_parse):
    """Test fetching RSS feed with no entries."""
    mock_feed = MagicMock()
    mock_feed.bozo = False
    mock_feed.entries = []
    mock_parse.return_value = mock_feed

    entries = fetch_rss_feed("https://example.com/feed.xml")

    assert len(entries) == 0


@patch('agent.fetcher.feedparser.parse')
def test_fetch_rss_feed_error(mock_parse):
    """Test fetching RSS feed with error."""
    mock_parse.side_effect = Exception("Network error")

    with pytest.raises(Exception):
        fetch_rss_feed("https://example.com/feed.xml")


def test_deduplicate_articles(db_session):
    """Test deduplicating articles based on URL."""
    # Add existing article to database
    existing_article = Article(
        title="Existing Article",
        url="https://example.com/existing",
        source="Test Source",
        published_at=datetime.now(),
        tags=["Test"],
        relevance_score=5,
    )
    db_session.add(existing_article)
    db_session.commit()

    # Create new and duplicate articles
    new_article = Article(
        title="New Article",
        url="https://example.com/new",
        source="Test Source",
        published_at=datetime.now(),
        tags=["Test"],
        relevance_score=5,
    )
    duplicate_article = Article(
        title="Duplicate Article",
        url="https://example.com/existing",  # Same URL as existing
        source="Test Source",
        published_at=datetime.now(),
        tags=["Test"],
        relevance_score=5,
    )

    articles = [new_article, duplicate_article]
    unique_articles = deduplicate_articles(articles, db_session)

    assert len(unique_articles) == 1
    assert unique_articles[0].url == "https://example.com/new"
