"""
Parses a locally saved krisha.kz HTML file and writes listings to JSON.

Usage:
    python parse_local.py
"""

import json
from pathlib import Path

from scraper.krisha_scraper import KrishaScraper

HTML_FILE = Path(__file__).parent / "page.html"
OUTPUT_FILE = Path(__file__).parent / "data" / "raw" / "krisha_astana_local.json"


def main():
    html = HTML_FILE.read_text(encoding="utf-8")
    scraper = KrishaScraper()
    listings = scraper._parse_page(html)
    print(f"Parsed {len(listings)} listings from {HTML_FILE.name}")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(listings, f, ensure_ascii=False, indent=2)
    print(f"Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
