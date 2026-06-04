import os
from pathlib import Path

BASE_DIR = Path(__file__).parent

DATA_RAW = BASE_DIR / "data" / "raw"
DATA_CLEANED = BASE_DIR / "data" / "cleaned"

BASE_URL = "https://krisha.kz"
LISTINGS_URL = "https://krisha.kz/prodazha/kvartiry/astana/"

# Scraper behaviour
REQUEST_DELAY_MIN = 2.0   # seconds between requests
REQUEST_DELAY_MAX = 5.0
MAX_PAGES = 50
TIMEOUT = 15

ASTANA_DISTRICTS = [
    "Алматы",
    "Байконур",
    "Есіл",
    "Нұра",
    "Сарыарқа",
    "Бостандык",  # legacy name still used in listings
]

# Approximate bounding box for Astana (lat/lon)
ASTANA_LAT_CENTER = 51.1605
ASTANA_LON_CENTER = 71.4704

# Database / queue (read from environment, with local dev defaults)
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://kirsha:kirsha123@localhost:5432/kirsha")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
