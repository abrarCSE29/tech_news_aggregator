"""RSS feed fetching and normalization for the Tech News Aggregator."""

import logging
import os
import sys
from datetime import datetime
from typing import List, Optional, Dict, Any
from urllib.parse import urlparse

# Add project root to Python path for imports to work
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import feedparser
from db.models import Article, RSSSource

logger = logging.getLogger(__name__)


def normalize_entry(entry, source_name: str) -> Article:
    """
    Normalize a feedparser entry to an Article object.

    Args:
        entry: Raw entry from feedparser (dict-like object)
        source_name: Name of the RSS source

    Returns:
        Article object with normalized fields
    """
    # Extract published date
    published_at = None
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        import time

        # Handle both struct_time (feedparser) and datetime (mocks/tests)
        if hasattr(entry.published_parsed, "timestamp"):
            # It's a datetime object
            published_at = entry.published_parsed
        else:
            # It's a struct_time from feedparser
            published_at = datetime.fromtimestamp(time.mktime(entry.published_parsed))
    elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
        import time

        if hasattr(entry.updated_parsed, "timestamp"):
            published_at = entry.updated_parsed
        else:
            published_at = datetime.fromtimestamp(time.mktime(entry.updated_parsed))

    # Extract URL - try different field names
    url = None
    if hasattr(entry, "link"):
        url = entry.link
    elif hasattr(entry, "id"):
        url = entry.id

    # Extract content
    content = ""
    if hasattr(entry, "content"):
        if isinstance(entry.content, list) and len(entry.content) > 0:
            content = entry.content[0].get("value", "")
    elif hasattr(entry, "summary"):
        content = entry.summary
    elif hasattr(entry, "description"):
        content = entry.description

    # Extract title
    title = entry.get("title", "Untitled")

    return Article(
        title=title,
        url=url or f"missing-{hash(str(entry))}",
        source=source_name,
        published_at=published_at,
        raw_content=content,
        tags=[],  # Will be populated by AI processor
        relevance_score=0,  # Will be populated by AI processor
    )


def fetch_rss_feed(url: str):
    """
    Fetch and parse an RSS feed.

    Args:
        url: URL of the RSS feed

    Returns:
        List of parsed entries

    Raises:
        Exception: If feed cannot be fetched or parsed
    """
    try:
        logger.info(f"Fetching RSS feed: {url}")
        feed = feedparser.parse(url)

        if feed.bozo:
            logger.warning(f"Feed parsing warning for {url}: {feed.bozo_exception}")

        if not feed.entries:
            logger.warning(f"No entries found in feed: {url}")
            return []

        logger.info(f"Found {len(feed.entries)} entries in feed: {url}")
        return feed.entries

    except Exception as e:
        logger.error(f"Error fetching RSS feed {url}: {e}")
        raise


def fetch_all_feeds(sources: List[RSSSource]) -> List[Article]:
    """
    Fetch articles from all active RSS sources.

    Args:
        sources: List of RSSSource objects

    Returns:
        List of Article objects (normalized)
    """
    all_articles = []

    for source in sources:
        try:
            entries = fetch_rss_feed(source.url)
            for entry in entries:
                article = normalize_entry(entry, source.name)
                all_articles.append(article)
        except Exception as e:
            logger.error(f"Error processing source {source.name}: {e}")
            continue

    logger.info(f"Total articles fetched: {len(all_articles)}")
    return all_articles


def deduplicate_articles(articles: List[Article], db_session) -> List[Article]:
    """
    Remove duplicate articles based on URL.

    Args:
        articles: List of Article objects
        db_session: Database session

    Returns:
        List of unique Article objects
    """
    from sqlalchemy import select

    # Get existing URLs from database
    existing_urls = set(db_session.execute(select(Article.url)).scalars().all())

    # Filter out duplicates
    unique_articles = [
        article for article in articles if article.url not in existing_urls
    ]

    logger.info(
        f"Found {len(unique_articles)} new articles out of {len(articles)} total"
    )
    return unique_articles
