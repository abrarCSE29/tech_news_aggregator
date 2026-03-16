"""Scheduler for the Tech News Aggregator."""

import logging
import os
import sys
from datetime import datetime
from typing import Optional

# Add project root to Python path for imports to work
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from apscheduler.schedulers.background import BackgroundScheduler  # noqa: E402
from apscheduler.triggers.interval import IntervalTrigger  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from config import settings  # noqa: E402
from db.models import RSSSource  # noqa: E402
from db.session import SessionLocal  # noqa: E402
from agent.fetcher import fetch_all_feeds, deduplicate_articles  # noqa: E402
from agent.processor import process_batch  # noqa: E402

logger = logging.getLogger(__name__)


def get_db_session() -> Session:
    """Get a database session."""
    return SessionLocal()


def run_pipeline(db: Optional[Session] = None):
    """
    Execute the full pipeline: fetch -> deduplicate -> process -> save.

    Args:
        db: Optional database session. If None, creates a new session.
    """
    logger.info("Starting pipeline execution...")
    start_time = datetime.utcnow()

    # Create session if not provided
    session_created = False
    if db is None:
        db = get_db_session()  # type: ignore[assignment]
        session_created = True

    try:
        # Step 1: Get RSS sources from environment variable
        rss_urls = settings.rss_feed_url_list

        if not rss_urls:
            logger.info(
                "No RSS feed URLs configured in RSS_FEED_URLS environment variable"
            )
            return

        logger.info(f"Found {len(rss_urls)} RSS feed URLs from configuration")

        # Step 2: Create or update RSS sources in database
        sources = []
        for url in rss_urls:
            source = db.query(RSSSource).filter(RSSSource.url == url).first()
            if not source:
                # Create new source
                source = RSSSource(
                    name=url.split("/")[2] if len(url.split("/")) > 2 else url,
                    url=url,
                    is_active=True,
                )
                db.add(source)
                logger.info(f"Added new RSS source: {url}")
            sources.append(source)

        db.commit()
        logger.info(f"Found/created {len(sources)} active RSS sources")

        # Step 3: Fetch articles from all sources
        # We need to refresh the sources from the database to get the proper attributes
        db.expire_all()
        sources = db.query(RSSSource).filter(RSSSource.url.in_(rss_urls)).all()
        articles = fetch_all_feeds(sources)
        logger.info(f"Fetched {len(articles)} articles from sources")

        # Step 3: Deduplicate articles
        unique_articles = deduplicate_articles(articles, db)
        logger.info(f"Found {len(unique_articles)} new articles after deduplication")

        if not unique_articles:
            logger.info("No new articles to process")
            return

        # Step 4: Process articles through AI pipeline
        processed_articles = process_batch(unique_articles)
        logger.info(f"Processed {len(processed_articles)} articles through AI pipeline")

        # Step 5: Save to database
        db.add_all(processed_articles)
        db.commit()

        # Step 6: Update last_fetched_at for sources
        for source in sources:
            source.last_fetched_at = datetime.utcnow()
        db.commit()

        elapsed_time = (datetime.utcnow() - start_time).total_seconds()
        logger.info(f"Pipeline completed in {elapsed_time:.2f} seconds")
        logger.info(f"Saved {len(processed_articles)} new articles to database")

    except Exception as e:
        logger.error(f"Error in pipeline execution: {e}")
        # Rollback on error
        db.rollback()
        raise
    finally:
        # Only close session if we created it
        if session_created:
            db.close()


def start_scheduler():
    """
    Start the background scheduler for the pipeline.
    """
    scheduler = BackgroundScheduler()

    # Add the pipeline job
    interval_minutes = settings.FETCH_INTERVAL_MINUTES
    scheduler.add_job(
        run_pipeline,
        trigger=IntervalTrigger(minutes=interval_minutes),
        id="pipeline_job",
        replace_existing=True,
    )

    # Start the scheduler
    scheduler.start()
    logger.info(
        f"Scheduler started. Pipeline will run every {interval_minutes} minutes"
    )

    return scheduler


def stop_scheduler(scheduler: BackgroundScheduler):
    """
    Stop the scheduler.

    Args:
        scheduler: The scheduler instance to stop
    """
    scheduler.shutdown()
    logger.info("Scheduler stopped")


if __name__ == "__main__":
    # Run the pipeline once when executed directly
    run_pipeline()
