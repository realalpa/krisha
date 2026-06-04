from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional

from backend.database import get_db
from backend.models import Listing
from backend.schemas import ListingOut, StatsOut

router = APIRouter()


@router.get("/", response_model=List[ListingOut])
def get_listings(
    rooms: Optional[int] = None,
    district: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    q = db.query(Listing)
    if rooms is not None:
        q = q.filter(Listing.rooms == rooms)
    if district:
        q = q.filter(Listing.district == district)
    if min_price is not None:
        q = q.filter(Listing.price_kzt >= min_price)
    if max_price is not None:
        q = q.filter(Listing.price_kzt <= max_price)
    return q.order_by(Listing.created_at.desc()).offset(offset).limit(limit).all()


@router.get("/stats", response_model=StatsOut)  # must be before /{id} to avoid conflict
def get_stats(db: Session = Depends(get_db)):
    row = db.query(
        func.count(Listing.id),
        func.avg(Listing.price_kzt),
        func.min(Listing.price_kzt),
        func.max(Listing.price_kzt),
        func.avg(Listing.area_m2),
        func.avg(Listing.price_per_m2),
    ).one()
    return StatsOut(
        total=row[0] or 0,
        avg_price=round(row[1] or 0, 0),
        min_price=row[2] or 0,
        max_price=row[3] or 0,
        avg_area=round(row[4] or 0, 1),
        avg_price_per_m2=round(row[5] or 0, 0),
    )


@router.get("/{listing_id}", response_model=ListingOut)
def get_listing(listing_id: int, db: Session = Depends(get_db)):
    listing = db.query(Listing).filter(Listing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Объявление не найдено")
    return listing
