from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import engine, Base
from backend.routers import listings, scraper

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Kirsha API", description="Astana apartment listings API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(listings.router, prefix="/listings", tags=["listings"])
app.include_router(scraper.router, prefix="/scraper", tags=["scraper"])


@app.get("/")
def root():
    return {"status": "ok", "docs": "/docs"}
