"""Test scheduler functionality."""

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime

from agent.scheduler import run_pipeline
from db.models import Article, RSSSource


def test_run_pipeline_empty(db_session):
    """Test running pipeline with no active sources."""
    # No sources in database
    run_pipeline(db=db_session)

    # Should complete without error


@patch("agent.scheduler.process_batch")
@patch("agent.scheduler.deduplicate_articles")
@patch("agent.scheduler.fetch_all_feeds")
@patch("agent.scheduler.settings")
def test_run_pipeline_with_articles(
    mock_settings, mock_fetch, mock_deduplicate, mock_process_batch, db_session
):
    """Test running pipeline with articles."""
    # Mock settings to include our test URL
    mock_settings.rss_feed_url_list = ["https://example.com/feed.xml"]

    # Add an active RSS source
    source = RSSSource(
        name="Test Feed",
        url="https://example.com/feed.xml",
        is_active=True,
    )
    db_session.add(source)
    db_session.commit()

    # Mock the fetch to return articles
    mock_articles = [
        Article(
            title="Test Article",
            url="https://example.com/article",
            source="Test Feed",
            published_at=datetime.now(),
            raw_content="Test content",
            tags=[],
            relevance_score=0,
        ),
    ]
    mock_fetch.return_value = mock_articles
    mock_deduplicate.return_value = mock_articles
    mock_process_batch.return_value = mock_articles

    # Run pipeline
    run_pipeline(db=db_session)

    # Verify mocks were called
    mock_fetch.assert_called_once()
    mock_deduplicate.assert_called_once()
    mock_process_batch.assert_called_once()

    # Verify source was updated
    updated_source = db_session.query(RSSSource).first()
    assert updated_source.last_fetched_at is not None


def test_run_pipeline_error_handling(db_session):
    """Test that pipeline handles errors gracefully."""
    # Add an active RSS source
    source = RSSSource(
        name="Test Feed",
        url="https://example.com/feed.xml",
        is_active=True,
    )
    db_session.add(source)
    db_session.commit()

    # Mock fetch to raise an error
    with patch("agent.scheduler.fetch_all_feeds", side_effect=Exception("Test error")):
        # Should raise exception
        with pytest.raises(Exception):
            run_pipeline(db=db_session)

    # Check that the error was logged (the important part is that the exception is raised)
    # The session was rolled back, so we can't easily check the state without a new session
    # For this test, we just verify that the exception is properly propagated
