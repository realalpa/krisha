# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# Kirsha — Astana Property Analyzer

Full-stack web service that scrapes apartment listings from krisha.kz for Astana and serves them through a REST API and Next.js dashboard.

## Stack
- **Scraper**: Playwright (headless Chromium) → requests fallback (`scraper/`)
- **Backend**: FastAPI + SQLAlchemy + PostgreSQL (`backend/`)
- **Task queue**: Celery + Redis (background scraping, daily schedule at 06:00)
- **Frontend**: Next.js 14 (Pages Router) + CSS Modules (`frontend/`)
- **Infra**: Docker Compose (`docker-compose.yml`)

## Claude responsibilities

Claude runs all Docker and infrastructure commands autonomously — build, up, restart, logs. Never ask the user to run these manually.

```bash
# Build all images
docker-compose build

# Start full stack
docker-compose up -d

# Rebuild and restart a specific service after code changes
docker-compose up -d --build backend

# Restart workers without rebuild (config-only changes)
docker-compose up worker beat --force-recreate -d

# View logs
docker-compose logs -f backend
docker-compose logs -f worker

# Stop everything
docker-compose down
```

## Running the project

```bash
# Full stack
docker-compose up --build

# Backend only (requires local PostgreSQL + Redis)
uvicorn backend.main:app --reload

# Frontend only
cd frontend && npm install && npm run dev

# Legacy CLI (still works)
python main.py scrape --pages 5
python main.py scrape --complex-id 3299
python main.py clean
```

URLs when running:
- Frontend: http://localhost:3000
- API + auto-docs: http://localhost:8000/docs

## Project layout

```
config.py              # URLs, paths, DB/Redis URLs, scraper tunables
main.py                # Legacy CLI (scrape / clean / stats / dashboard)
docker-compose.yml     # db, redis, backend, worker, beat, frontend

scraper/
  krisha_scraper.py    # KrishaScraper — Playwright primary, requests fallback
  utils.py             # parse_price, parse_area, parse_floor, parse_rooms

backend/
  main.py              # FastAPI app, CORS, route registration, DB table creation
  database.py          # SQLAlchemy engine, SessionLocal, get_db() dependency
  models.py            # Listing ORM model (maps to `listings` table)
  schemas.py           # Pydantic schemas: ListingOut, StatsOut, ScrapeTaskOut
  celery_app.py        # Celery instance + beat schedule (daily 06:00)
  tasks.py             # scrape_task: runs KrishaScraper, dedupes by krisha_id, saves to DB
  routers/
    listings.py        # GET /listings (filters: rooms, district, price range), GET /listings/stats
    scraper.py         # POST /scraper/start, GET /scraper/status/{task_id}

frontend/
  pages/index.js       # Main page: stats bar, filters, listing cards grid, scrape trigger
  styles/              # globals.css + Home.module.css

data/
  cleaner.py           # Legacy: load_raw() + clean() + save() to CSV
  raw/                 # Raw JSON from scraper
  cleaned/             # listings.csv / listings.json (legacy pipeline)
```

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/listings/` | Listings with optional `rooms`, `district`, `min_price`, `max_price`, `limit`, `offset` |
| GET | `/listings/stats` | Aggregate stats (count, avg/min/max price, avg area, avg price/m²) |
| POST | `/scraper/start` | Enqueue a scrape task; returns `task_id` |
| GET | `/scraper/status/{task_id}` | Celery task status and result |

## Key design decisions

**Anti-bot bypass**: Playwright masks `navigator.webdriver`, sets real UA/locale/viewport, warms up on homepage for cookies. Falls back to a `requests.Session` with the same stealth headers if Playwright returns a blocked/short page.

**Deduplication**: `tasks.py` checks `krisha_id` (the card's `data-id` attribute) before inserting — re-running a scrape never creates duplicates.

**HTML structure quirk**: Listing cards don't always have `.a-card__parameters-item` elements. When absent, area and floor are parsed from the title string `"2-комн. · 65 м² · 5/12 этаж"` using targeted regexes.

**Complex filtering**: URL param is `das[complex][0]=<ID>`. Arena Unity = `3299`.

**DB schema on startup**: `Base.metadata.create_all(bind=engine)` in `backend/main.py` creates all tables automatically on first run — no migration tool needed.

## Data flow

```
krisha.kz ──► KrishaScraper ──► Celery task ──► PostgreSQL (listings table)
                                                        │
                                                        ▼
                                              FastAPI /listings/*
                                                        │
                                                        ▼
                                              Next.js frontend
```
