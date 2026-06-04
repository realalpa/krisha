"""Filter and summarise listings by Astana district."""

from typing import Optional
import pandas as pd


def filter_by_district(df: pd.DataFrame, district: Optional[str]) -> pd.DataFrame:
    """Return rows matching the given district. None returns all rows."""
    if not district or district.lower() == "all":
        return df
    return df[df["district"].str.lower() == district.lower()].copy()


def filter_by_price_range(
    df: pd.DataFrame, min_price: Optional[int] = None, max_price: Optional[int] = None
) -> pd.DataFrame:
    result = df.copy()
    if min_price is not None:
        result = result[result["price_kzt"] >= min_price]
    if max_price is not None:
        result = result[result["price_kzt"] <= max_price]
    return result


def filter_by_rooms(df: pd.DataFrame, rooms: list[int]) -> pd.DataFrame:
    if not rooms:
        return df
    return df[df["rooms"].isin(rooms)].copy()


def filter_by_area(
    df: pd.DataFrame, min_area: Optional[float] = None, max_area: Optional[float] = None
) -> pd.DataFrame:
    result = df.copy()
    if min_area is not None:
        result = result[result["area_m2"] >= min_area]
    if max_area is not None:
        result = result[result["area_m2"] <= max_area]
    return result


def summarize_by_district(df: pd.DataFrame) -> pd.DataFrame:
    """Count of listings and median price per district."""
    df = df.copy()
    df["price_per_m2"] = df["price_kzt"] / df["area_m2"].replace(0, float("nan"))
    return (
        df.groupby("district", dropna=False)
        .agg(
            listings=("price_kzt", "count"),
            median_price_kzt=("price_kzt", "median"),
            median_price_per_m2=("price_per_m2", "median"),
            median_area_m2=("area_m2", "median"),
        )
        .reset_index()
        .sort_values("listings", ascending=False)
    )
