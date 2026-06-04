import os
from redis import Redis
from backend.celery_app import celery
from backend.database import SessionLocal
from backend.models import Listing

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
SCRAPE_LOCK_KEY = "kirsha:scrape_lock"
SCRAPE_LOCK_TTL = 3600  # 1 hour max — auto-releases if worker crashes


def _redis() -> Redis:
    return Redis.from_url(REDIS_URL)


@celery.task(name="backend.tasks.scrape_task", bind=True, max_retries=2)
def scrape_task(self, pages: int = 20, complex_id: int = None):
    r = _redis()
    lock = r.lock(SCRAPE_LOCK_KEY, timeout=SCRAPE_LOCK_TTL)

    if not lock.acquire(blocking=False):
        return {"skipped": True, "reason": "другой скрапинг уже запущен"}

    try:
        return _run_scrape(self, pages, complex_id)
    finally:
        try:
            lock.release()
        except Exception:
            pass


def _run_scrape(task, pages: int, complex_id: int | None) -> dict:
    from scraper import KrishaScraper

    listings = []
    scraper = KrishaScraper()
    try:
        if complex_id:
            listings = scraper.run_by_complex(complex_id=complex_id, max_pages=pages)
        else:
            listings = scraper.run(max_pages=pages)
    except Exception as exc:
        raise task.retry(exc=exc, countdown=60)
    finally:
        scraper.close()

    if not listings:
        return {"saved": 0, "total": 0, "note": "скрапер не вернул объявлений"}

    db = SessionLocal()
    try:
        saved = 0
        for item in listings:
            krisha_id = str(item["id"]) if item.get("id") is not None else None
            if not krisha_id:
                continue
            if db.query(Listing).filter(Listing.krisha_id == krisha_id).first():
                continue
            price = item.get("price_kzt")
            area = item.get("area_m2")
            price_per_m2 = round(price / area, 0) if price and area else None
            db.add(Listing(
                krisha_id=krisha_id,
                url=item.get("url"),
                price_kzt=price,
                rooms=item.get("rooms"),
                area_m2=area,
                floor=item.get("floor"),
                total_floors=item.get("total_floors"),
                address=item.get("address"),
                district=item.get("district"),
                photo_url=item.get("photo_url"),
                price_per_m2=price_per_m2,
                scraped_at=item.get("scraped_at"),
            ))
            saved += 1
        db.commit()
        return {"saved": saved, "total": len(listings)}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
