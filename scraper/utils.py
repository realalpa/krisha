import time
import random
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def random_delay(min_s: float = 2.0, max_s: float = 5.0) -> None:
    time.sleep(random.uniform(min_s, max_s))


def build_headers(user_agent: str) -> dict:
    return {
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "ru-RU,ru;q=0.9,kk;q=0.8,en-US;q=0.7,en;q=0.6",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
    }


def parse_price(raw: str) -> Optional[int]:
    """Extract integer price in KZT from a raw price string."""
    digits = re.sub(r"[^\d]", "", raw)
    return int(digits) if digits else None


def parse_area(raw: str) -> Optional[float]:
    """Extract float area in m² from strings like '65 м²' or '65/32/10 м²'."""
    match = re.search(r"([\d]+(?:[.,][\d]+)?)", raw)
    if match:
        return float(match.group(1).replace(",", "."))
    return None


def parse_rooms(raw: str) -> Optional[int]:
    """Extract room count from strings like '3-комнатная' or '3 ком.'."""
    match = re.search(r"(\d+)", raw)
    return int(match.group(1)) if match else None


def parse_floor(raw: str) -> tuple[Optional[int], Optional[int]]:
    """Return (floor, total_floors) from strings like '5/12 эт.'"""
    match = re.search(r"(\d+)/(\d+)", raw)
    if match:
        return int(match.group(1)), int(match.group(2))
    return None, None
