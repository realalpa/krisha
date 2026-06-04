"""Price-per-square-metre statistics over a DataFrame of cleaned listings."""

import pandas as pd
import numpy as np


def price_per_sqm(df: pd.DataFrame) -> pd.Series:
    """Return a Series with price/m² for each row; NaN where data is missing."""
    mask = (df["price_kzt"] > 0) & (df["area_m2"] > 0)
    result = pd.Series(np.nan, index=df.index)
    result[mask] = df.loc[mask, "price_kzt"] / df.loc[mask, "area_m2"]
    return result


def compute_price_stats(df: pd.DataFrame, group_by: str = "district") -> pd.DataFrame:
    """
    Aggregate price-per-m² statistics grouped by a column.

    Returns a DataFrame with columns: count, mean, median, std, min, max, p25, p75.
    """
    df = df.copy()
    df["price_per_m2"] = price_per_sqm(df)
    valid = df.dropna(subset=["price_per_m2", group_by])

    stats = (
        valid.groupby(group_by)["price_per_m2"]
        .agg(
            count="count",
            mean="mean",
            median="median",
            std="std",
            min="min",
            max="max",
            p25=lambda x: x.quantile(0.25),
            p75=lambda x: x.quantile(0.75),
        )
        .reset_index()
        .sort_values("median", ascending=False)
    )
    return stats


def overall_stats(df: pd.DataFrame) -> dict:
    """Return a flat dict of city-wide statistics."""
    ppm = price_per_sqm(df).dropna()
    return {
        "total_listings": len(df),
        "listings_with_price": int(ppm.count()),
        "mean_price_per_m2": round(ppm.mean(), 0),
        "median_price_per_m2": round(ppm.median(), 0),
        "min_price": int(df["price_kzt"].min()),
        "max_price": int(df["price_kzt"].max()),
        "mean_area_m2": round(df["area_m2"].mean(), 1),
    }


def price_distribution_by_rooms(df: pd.DataFrame) -> pd.DataFrame:
    """Median price and price/m² broken down by room count."""
    df = df.copy()
    df["price_per_m2"] = price_per_sqm(df)
    valid = df.dropna(subset=["rooms", "price_kzt"])
    return (
        valid.groupby("rooms")
        .agg(
            count=("price_kzt", "count"),
            median_price=("price_kzt", "median"),
            median_price_per_m2=("price_per_m2", "median"),
            median_area=("area_m2", "median"),
        )
        .reset_index()
        .sort_values("rooms")
    )
