"""
Load raw JSON from data/raw/, clean and deduplicate, save to data/cleaned/.

Usage:
    python data/cleaner.py
"""

import json
import logging
from pathlib import Path

import pandas as pd

from config import DATA_RAW, DATA_CLEANED

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def load_raw(raw_dir: Path = DATA_RAW) -> pd.DataFrame:
    frames = []
    for f in sorted(raw_dir.glob("*.json")):
        with open(f, encoding="utf-8") as fp:
            data = json.load(fp)
        if not data:
            logger.warning("Skipping empty file %s", f.name)
            continue
        frames.append(pd.DataFrame(data))
        logger.info("Loaded %s (%d rows)", f.name, len(data))
    if not frames:
        raise FileNotFoundError(
            f"No usable listings found in {raw_dir}. "
            "Run the scraper first: python main.py scrape"
        )
    return pd.concat(frames, ignore_index=True)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    required = {"id", "price_kzt", "area_m2"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Raw data is missing required columns: {sorted(missing)}. "
            f"Present columns: {sorted(df.columns.tolist())}"
        )

    # Deduplicate by listing id
    df = df.drop_duplicates(subset=["id"], keep="last").copy()

    # Type coercions
    for col in ["price_kzt", "rooms", "floor", "total_floors"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    df["area_m2"] = pd.to_numeric(df["area_m2"], errors="coerce")

    # Drop rows that are unusable
    df = df.dropna(subset=["price_kzt", "area_m2"])
    df = df[df["price_kzt"] > 0]
    df = df[df["area_m2"] > 0]

    # Derived column
    df["price_per_m2"] = (df["price_kzt"] / df["area_m2"]).round(0)

    # Remove obvious outliers (< 50k KZT/m² or > 3M KZT/m²)
    df = df[(df["price_per_m2"] >= 50_000) & (df["price_per_m2"] <= 3_000_000)]

    df = df.reset_index(drop=True)
    logger.info("Cleaned dataset: %d rows", len(df))
    return df


def save(df: pd.DataFrame, output_dir: Path = DATA_CLEANED) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "listings.csv"
    json_path = output_dir / "listings.json"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    df.to_json(json_path, orient="records", force_ascii=False, indent=2)
    logger.info("Saved to %s and %s", csv_path, json_path)


if __name__ == "__main__":
    df = load_raw()
    df = clean(df)
    save(df)
