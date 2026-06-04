"""
Scrapes apartment sale listings from krisha.kz for Astana.
Uses Playwright (headless Chromium) as primary driver to bypass anti-bot,
with a stealth-header requests session as fallback.

Usage:
    scraper = KrishaScraper()
    listings = scraper.run(max_pages=10)
    listings = scraper.run_by_complex(complex_id=12345, max_pages=5)
    scraper.save(listings)

One-time setup for Playwright:
    pip install playwright
    playwright install chromium
"""

import json
import logging
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from bs4 import BeautifulSoup

from config import BASE_URL, DATA_RAW, LISTINGS_URL, MAX_PAGES, REQUEST_DELAY_MAX, REQUEST_DELAY_MIN, TIMEOUT
from scraper.utils import parse_area, parse_floor, parse_price, parse_rooms, random_delay

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

_STEALTH_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,image/apng,*/*;q=0.8,"
        "application/signed-exchange;v=b3;q=0.7"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,kk;q=0.8,en-US;q=0.7,en;q=0.6",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-CH-UA": '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
    "Sec-CH-UA-Mobile": "?0",
    "Sec-CH-UA-Platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
    "DNT": "1",
}

# Patches that mask headless Chromium automation signals
_WEBDRIVER_MASK_SCRIPT = """
// Убираем признаки автоматизации
Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
Object.defineProperty(navigator, 'languages', {get: () => ['ru-RU', 'ru', 'en-US', 'en']});
Object.defineProperty(navigator, 'hardwareConcurrency', {get: () => 4});
Object.defineProperty(navigator, 'deviceMemory', {get: () => 8});

// Имитируем реальные плагины браузера
const pluginData = [
  {name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer', description: 'Portable Document Format'},
  {name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai', description: ''},
  {name: 'Native Client', filename: 'internal-nacl-plugin', description: ''},
];
Object.defineProperty(navigator, 'plugins', {get: () => pluginData});

// Chrome runtime
window.chrome = {
  app: {isInstalled: false, InstallState: {DISABLED: 'disabled', INSTALLED: 'installed', NOT_INSTALLED: 'not_installed'}, RunningState: {CANNOT_RUN: 'cannot_run', READY_TO_RUN: 'ready_to_run', RUNNING: 'running'}},
  runtime: {OnInstalledReason: {}, OnRestartRequiredReason: {}, PlatformArch: {}, PlatformOs: {}, RequestUpdateCheckStatus: {}},
};

// Permissions API
const originalQuery = window.navigator.permissions.query;
window.navigator.permissions.query = (parameters) =>
  parameters.name === 'notifications'
    ? Promise.resolve({state: Notification.permission})
    : originalQuery(parameters);

// WebGL vendor
const getParameter = WebGLRenderingContext.prototype.getParameter;
WebGLRenderingContext.prototype.getParameter = function(parameter) {
  if (parameter === 37445) return 'Intel Inc.';
  if (parameter === 37446) return 'Intel Iris OpenGL Engine';
  return getParameter.apply(this, [parameter]);
};
"""

# Только реальные полные блокировки — «captcha» в JS-коде страницы НЕ является блокировкой
_HARD_BLOCKS = ["ddos-guard", "cloudflare ray id", "just a moment...", "please complete the security check"]


def _page_url(base: str, complex_id: Optional[int], page: int) -> str:
    parts: list[str] = []
    if complex_id:
        parts.append(f"das[complex][0]={complex_id}")
    if page > 1:
        parts.append(f"page={page}")
    return base + ("?" + "&".join(parts) if parts else "")


def _is_real_page(html: str) -> bool:
    if not html or len(html) < 8_000:
        return False
    lower = html.lower()
    # Только жёсткие блокировки — слово «captcha» в JS-коде страницы не считается
    if any(sig in lower for sig in _HARD_BLOCKS):
        return False
    # Страница реальная если содержит карточки объявлений
    return 'a-card' in lower


class KrishaScraper:
    def __init__(self):
        self._pw_cm = None    # sync_playwright() context manager handle
        self._pw = None       # SyncPlaywright instance
        self._browser = None
        self._page = None
        self._session = None  # requests.Session (fallback)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self, max_pages: int = MAX_PAGES) -> list[dict]:
        return self._scrape(complex_id=None, max_pages=max_pages)

    def run_by_complex(self, complex_id: int, max_pages: int = MAX_PAGES) -> list[dict]:
        """Scrape listings filtered to a specific residential complex ID."""
        logger.info("Filtering by complex_id=%d", complex_id)
        return self._scrape(complex_id=complex_id, max_pages=max_pages)

    def save(self, listings: list[dict], output_dir: Path = DATA_RAW) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = output_dir / f"krisha_astana_{timestamp}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(listings, f, ensure_ascii=False, indent=2)
        logger.info("Saved %d listings to %s", len(listings), path)
        return path

    def close(self):
        self._close_playwright()
        if self._session:
            self._session.close()
            self._session = None

    def __del__(self):
        self.close()

    # ------------------------------------------------------------------
    # Scraping loop
    # ------------------------------------------------------------------

    def _scrape(self, complex_id: Optional[int], max_pages: int) -> list[dict]:
        listings: list[dict] = []
        for page in range(1, max_pages + 1):
            url = _page_url(LISTINGS_URL, complex_id, page)
            logger.info("Page %d/%d — %s", page, max_pages, url)
            html = self._fetch(url)
            if html is None:
                logger.warning("Failed to fetch page %d — stopping.", page)
                break
            page_listings = self._parse_page(html)
            if not page_listings:
                logger.info("No listings on page %d — last page reached.", page)
                break
            listings.extend(page_listings)
            logger.info("  +%d listings (total %d)", len(page_listings), len(listings))
            random_delay(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX)
        return listings

    # ------------------------------------------------------------------
    # Fetch — Playwright primary, requests fallback
    # ------------------------------------------------------------------

    def _fetch(self, url: str) -> Optional[str]:
        html = self._fetch_playwright(url)
        if html and _is_real_page(html):
            return html
        if html:
            logger.warning("Playwright returned a blocked/empty page — trying requests fallback.")
        return self._fetch_requests(url)

    def _fetch_playwright(self, url: str) -> Optional[str]:
        try:
            from playwright.sync_api import sync_playwright  # noqa: F401
        except ImportError:
            logger.warning(
                "playwright not installed. Run: pip install playwright && playwright install chromium"
            )
            return None

        try:
            self._ensure_playwright()
            from playwright.sync_api import TimeoutError as PWTimeout

            self._page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT * 1_000)
            try:
                self._page.wait_for_selector("div.a-card", timeout=8_000)
            except PWTimeout:
                pass  # page may legitimately have 0 cards (e.g. last page)
            return self._page.content()
        except Exception as e:
            logger.error("Playwright error on %s: %s", url, e)
            self._close_playwright()  # force re-init on next call
            return None

    def _ensure_playwright(self):
        if self._pw is not None:
            return
        from playwright.sync_api import sync_playwright

        self._pw_cm = sync_playwright()
        self._pw = self._pw_cm.__enter__()
        self._browser = self._pw.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                "--disable-dev-shm-usage",
            ],
        )
        self._page = self._browser.new_page(
            user_agent=_STEALTH_HEADERS["User-Agent"],
            locale="ru-RU",
            viewport={"width": 1366, "height": 768},
            extra_http_headers={k: v for k, v in _STEALTH_HEADERS.items() if k != "User-Agent"},
        )
        self._page.add_init_script(_WEBDRIVER_MASK_SCRIPT)
        # playwright-stealth patches dozens of additional fingerprint leaks
        try:
            from playwright_stealth import stealth_sync
            stealth_sync(self._page)
        except ImportError:
            pass
        # Visit homepage first to collect session cookies and appear organic
        try:
            self._page.goto(BASE_URL, wait_until="domcontentloaded", timeout=TIMEOUT * 1_000)
            time.sleep(2)
        except Exception:
            pass

    def _close_playwright(self):
        for attr in ("_browser", "_pw_cm"):
            obj = getattr(self, attr, None)
            if obj is None:
                continue
            try:
                obj.close() if attr == "_browser" else obj.__exit__(None, None, None)
            except Exception:
                pass
        self._pw = None
        self._pw_cm = None
        self._browser = None
        self._page = None

    def _fetch_requests(self, url: str) -> Optional[str]:
        import requests

        if self._session is None:
            self._session = requests.Session()
            # Warm up: load homepage to receive site cookies
            try:
                self._session.get(BASE_URL, headers=_STEALTH_HEADERS, timeout=TIMEOUT)
                time.sleep(1.5)
            except Exception:
                pass

        headers = {**_STEALTH_HEADERS, "Referer": BASE_URL + "/", "Sec-Fetch-Site": "same-origin"}
        try:
            resp = self._session.get(url, headers=headers, timeout=TIMEOUT)
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            logger.error("Requests fallback error: %s", e)
            return None

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------

    def _parse_page(self, html: str) -> list[dict]:
        soup = BeautifulSoup(html, "lxml")
        cards = soup.select("div.a-card")
        return [r for card in cards if (r := self._parse_card(card))]

    def _parse_card(self, card) -> Optional[dict]:
        try:
            price_tag = card.select_one(".a-card__price")
            price = parse_price(price_tag.get_text(strip=True) if price_tag else "")

            title_tag = card.select_one(".a-card__title")
            title_raw = title_tag.get_text(strip=True) if title_tag else ""
            rooms = parse_rooms(title_raw)

            # Try dedicated parameter chips first; fall back to the title string
            # (saved pages embed area/floor directly in the title: "2-комн. · 65 м² · 5/12 этаж")
            area: Optional[float] = None
            floor: Optional[int] = None
            total_floors: Optional[int] = None
            for p in card.select(".a-card__parameters-item"):
                text = p.get_text(strip=True)
                if "м²" in text and area is None:
                    area = parse_area(text)
                if "эт" in text and floor is None:
                    floor, total_floors = parse_floor(text)

            if area is None and "м²" in title_raw:
                m = re.search(r"([\d]+(?:[.,][\d]+)?)\s*м²", title_raw)
                if m:
                    area = float(m.group(1).replace(",", "."))

            if floor is None:
                floor, total_floors = parse_floor(title_raw)

            address_tag = card.select_one(".a-card__subtitle")
            address = address_tag.get_text(strip=True) if address_tag else ""

            # Handle both relative (/a/show/123) and absolute (https://krisha.kz/...) hrefs
            link_tag = card.select_one("a.a-card__title")
            href = link_tag.get("href", "") if link_tag else ""
            listing_url = href if href.startswith("http") else (BASE_URL + href if href else "")

            # Prefer the data-id attribute; fall back to extracting digits from the URL path
            raw_id = card.get("data-id") or card.get("data-product-id")
            if raw_id:
                listing_id: Optional[int] = int(raw_id)
            else:
                id_match = re.search(r"/(\d+)(?:\.html|\?|$)", listing_url)
                listing_id = int(id_match.group(1)) if id_match else None

            img_tag = card.select_one("img.a-card__image, img.a-image__img")
            photo_url = img_tag.get("src", "") if img_tag else ""

            if price is None and area is None:
                return None

            return {
                "id": listing_id,
                "url": listing_url,
                "price_kzt": price,
                "rooms": rooms,
                "area_m2": area,
                "floor": floor,
                "total_floors": total_floors,
                "address": address,
                "district": self._extract_district(address),
                "photo_url": photo_url,
                "scraped_at": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.debug("Card parse error: %s", e)
            return None

    @staticmethod
    def _extract_district(address: str) -> Optional[str]:
        district_keywords = {
            "Есіл": ["есіл", "esil", "есил"],
            "Алматы": ["алматы р-н", "алматинский"],
            "Байконур": ["байконур"],
            "Нұра": ["нұра", "нура"],
            "Сарыарқа": ["сарыарқа", "сарыарка"],
        }
        lower = address.lower()
        for district, keywords in district_keywords.items():
            if any(kw in lower for kw in keywords):
                return district
        return None
