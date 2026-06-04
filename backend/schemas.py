from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ListingOut(BaseModel):
    id: int
    krisha_id: Optional[str]
    url: Optional[str]
    price_kzt: Optional[float]
    rooms: Optional[int]
    area_m2: Optional[float]
    floor: Optional[int]
    total_floors: Optional[int]
    address: Optional[str]
    district: Optional[str]
    photo_url: Optional[str]
    price_per_m2: Optional[float]
    created_at: Optional[datetime]

    model_config = {"from_attributes": True}


class StatsOut(BaseModel):
    total: int
    avg_price: float
    min_price: float
    max_price: float
    avg_area: float
    avg_price_per_m2: float


class ScrapeTaskOut(BaseModel):
    task_id: str
    status: str
