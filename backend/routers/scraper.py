import os
from redis import Redis
from fastapi import APIRouter, HTTPException
from backend.schemas import ScrapeTaskOut
from backend.tasks import SCRAPE_LOCK_KEY, REDIS_URL

router = APIRouter()


def _is_scraping() -> bool:
    return Redis.from_url(REDIS_URL).exists(SCRAPE_LOCK_KEY) == 1


@router.post("/start", response_model=ScrapeTaskOut)
def start_scrape(pages: int = 20, complex_id: int = None):
    if _is_scraping():
        raise HTTPException(status_code=409, detail="Скрапинг уже запущен. Дождитесь завершения.")
    try:
        from backend.tasks import scrape_task
        task = scrape_task.delay(pages=pages, complex_id=complex_id)
        return ScrapeTaskOut(task_id=task.id, status="started")
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Celery недоступен: {e}")


@router.get("/status/{task_id}")
def get_status(task_id: str):
    try:
        from backend.celery_app import celery
        task = celery.AsyncResult(task_id)
        return {
            "task_id": task_id,
            "status": task.status,
            "result": task.result,
            "is_scraping": _is_scraping(),
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Celery недоступен: {e}")


@router.get("/active")
def get_active():
    return {"is_scraping": _is_scraping()}
