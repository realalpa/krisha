from sqlalchemy import Column, Integer, Float, String, DateTime
from sqlalchemy.sql import func
from backend.database import Base


class Listing(Base):
    __tablename__ = "listings"

    id = Column(Integer, primary_key=True)
    krisha_id = Column(String, unique=True, index=True)
    url = Column(String)
    price_kzt = Column(Float)
    rooms = Column(Integer)
    area_m2 = Column(Float)
    floor = Column(Integer)
    total_floors = Column(Integer)
    address = Column(String)
    district = Column(String)
    photo_url = Column(String)
    price_per_m2 = Column(Float)
    scraped_at = Column(String)
    created_at = Column(DateTime, server_default=func.now())
