# Tech News Aggregator

AI-powered tech news aggregator that collects articles from RSS feeds, processes them using LangChain (Google Gemini), and serves them via a REST API.

## Features

- **RSS Feed Aggregation**: Fetch articles from multiple tech news sources
- **AI Processing**: Auto-tag and relevance-rank articles using LangChain
- **REST API**: Clean API for retrieving processed articles
- **Scheduled Updates**: Background scheduler for automatic updates
- **Deduplication**: Prevents duplicate articles using URL constraints

## Tech Stack

- Python 3.11+
- FastAPI - REST API framework
- PostgreSQL - Database
- SQLAlchemy 2.x - ORM
- LangChain - AI orchestration
- Google Gemini - LLM provider
- APScheduler - Background scheduling
- Alembic - Database migrations

## Project Structure

```
tech_news_aggregator/
├── agent/
│   ├── scheduler.py       # APScheduler setup and pipeline orchestration
│   ├── fetcher.py         # RSS feed fetching & normalization
│   └── processor.py       # LangChain AI tagging + ranking
├── api/
│   ├── main.py            # FastAPI app entry point
│   └── routes/
│       └── articles.py    # Article endpoints
├── db/
│   ├── models.py          # SQLAlchemy models
│   ├── session.py         # DB engine & session management
│   └── migrations/        # Alembic migrations
├── tests/
│   ├── test_api.py        # API endpoint tests
│   ├── test_fetcher.py    # RSS fetcher tests
│   ├── test_processor.py  # AI processor tests
│   └── test_scheduler.py  # Scheduler tests
├── config.py              # Settings management
├── .env                   # Environment variables (gitignored)
├── .env.example           # Template for environment variables
└── requirements.txt       # Python dependencies
```

## Setup & Installation

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Set up PostgreSQL database** (or use Docker):
   ```bash
   docker run --name newsdb -e POSTGRES_PASSWORD=password -e POSTGRES_USER=user -e POSTGRES_DB=newsdb -p 5432:5432 -d postgres:15
   ```

4. **Run database migrations**:
   ```bash
   python -m alembic upgrade head
   ```

5. **Create initial RSS sources** (optional):
   ```bash
   python -c "
   from db.session import SessionLocal
   from db.models import RSSSource
   
   db = SessionLocal()
   sources = [
       RSSSource(name='Hacker News', url='https://hnrss.org/frontpage', is_active=True),
       RSSSource(name='TechCrunch', url='https://techcrunch.com/feed/', is_active=True),
       RSSSource(name='Ars Technica', url='https://feeds.arstechnica.com/arstechnica/index', is_active=True),
   ]
   db.add_all(sources)
   db.commit()
   print(f'Added {len(sources)} RSS sources')
   "
   ```

## Running the Application

### API Server
```bash
uvicorn api.main:app --reload
```

### Background Scheduler
```bash
python agent/scheduler.py
```

### Both simultaneously
```bash
# Terminal 1: API server
uvicorn api.main:app --reload

# Terminal 2: Scheduler
python agent/scheduler.py
```

## Testing

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_api.py

# Run specific test function
pytest tests/test_api.py::test_get_articles

# Run with coverage
pytest --cov=.
```

## API Endpoints

### GET /api/v1/articles
Get paginated list of articles.

**Query Parameters:**
- `tag`: Filter by tag (e.g., `?tag=AI`)
- `sort`: Sort by `date` (default) or `relevance`
- `page`: Page number (default: 1)
- `limit`: Items per page (default: 20, max: 100)

**Example:**
```bash
curl "http://localhost:8000/api/v1/articles?tag=AI&sort=relevance&page=1&limit=10"
```

### GET /api/v1/articles/{id}
Get a single article by ID.

### GET /health
Health check endpoint.

## Configuration

The application uses environment variables for configuration. See `.env.example` for available options.

## Code Quality

The project uses:
- **Ruff** for linting and formatting
- **MyPy** for type checking
- **Pytest** for testing

Run quality checks:
```bash
ruff check .
ruff format .
mypy .
```
