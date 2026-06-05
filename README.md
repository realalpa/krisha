# Kirsha — Astana Property Analyzer

A full-stack web app that scrapes apartment listings from [krisha.kz](https://krisha.kz) for Astana and lets you search, filter, and analyze them through a clean dashboard.

---

## What it does

- **Scrapes** apartment listings from krisha.kz automatically (daily at 06:00) or on demand
- **Filters** by residential complex (ЖК), rooms, district, price range, year built
- **Search** by complex name — supports both Cyrillic and Latin input (Arena Unity, Greenline, etc.)
- **Scrape by ЖК** — click a complex in search results and collect only its listings
- **Live overlay** during scraping — shows progress and how many new listings were added
- **3 languages** — Russian, Kazakh, English (saved to localStorage)
- **Detail pages** for each listing with all parameters + link to original on krisha.kz

---

## Stack

| Layer | Technology |
|-------|-----------|
| Scraper | Playwright (headless Chromium) + requests fallback |
| Backend | FastAPI + SQLAlchemy + PostgreSQL |
| Task queue | Celery + Redis (background scraping) |
| Frontend | Next.js 14 (Pages Router) + CSS Modules |
| Infra | Docker Compose |
| Standalone | `server.py` — runs without Docker/Celery/Redis |

---

## Quick start (Docker)

```bash
# Clone the repo
git clone https://github.com/realalpa/kirsha.git
cd kirsha

# Start everything
docker-compose up --build
```

- Frontend: http://localhost:3000
- API docs: http://localhost:8000/docs
- Dashboard: http://localhost:8501

---

## Quick start (standalone, no Docker)

```bash
# Install dependencies
pip install -r requirements.txt

# Start the API bridge (uses SQLite by default)
python server.py

# Or point it at PostgreSQL
DATABASE_URL=postgresql://user:pass@localhost:5432/kirsha python server.py

# Start the frontend
cd frontend
npm install
npm run dev
```

- Frontend: http://localhost:3000
- API: http://localhost:8080/docs

---

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/listings/` | Listings — filter by `q`, `rooms`, `district`, `min_price`, `max_price`, `year_built_from`, `year_built_to` |
| GET | `/listings/stats` | Aggregate stats (count, avg/min price, avg area) |
| GET | `/listings/{id}` | Single listing by ID |
| GET | `/listings/suggestions` | Autocomplete suggestions for search bar |
| POST | `/scraper/start` | Start a scrape task |
| GET | `/scraper/active` | `{"is_scraping": bool}` |
| GET | `/complexes/suggest` | Search residential complexes by name |

---

## Project structure

```
kirsha/
├── scraper/
│   ├── krisha_scraper.py   # Playwright scraper with pagination + filters
│   └── utils.py            # Price, area, floor, year parsers
├── backend/
│   ├── main.py             # FastAPI app
│   ├── models.py           # SQLAlchemy ORM (listings, jk_complexes)
│   ├── tasks.py            # Celery tasks (scrape, fetch complexes)
│   └── routers/            # listings, scraper, complexes
├── frontend/
│   ├── pages/              # index.js, listing/[id].js
│   ├── styles/             # CSS Modules (dark theme)
│   └── lib/translations.js # RU / KK / EN strings
├── server.py               # Standalone API (no Docker needed)
├── docker-compose.yml
└── config.py
```

---

## Features in detail

**Smart search**
Type in Latin or Cyrillic — the backend transliterates automatically.
`arena unity` → finds `Arena Unity`, `barys` → finds `Барыс`

**Scrape by complex**
Search for a ЖК → click "Собрать объявления" → scraper runs and tags all collected listings with that complex name → filter auto-applies on completion.

**Deduplication**
Re-running a scrape never creates duplicates — listings are matched by `krisha_id`.

**Pagination**
Follows `next page` links on krisha.kz instead of blind page number guessing.

---

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | SQLite `data/kirsha.db` | PostgreSQL connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis for Celery |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8080` | API URL for frontend |

---

## License

MIT
