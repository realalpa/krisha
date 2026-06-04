"""
Streamlit dashboard for Astana property analysis.

Run with:
    streamlit run dashboard/app.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import plotly.express as px
import streamlit as st

from analytics.district_filter import (
    filter_by_area,
    filter_by_district,
    filter_by_price_range,
    filter_by_rooms,
    summarize_by_district,
)
from analytics.price_stats import (
    compute_price_stats,
    overall_stats,
    price_distribution_by_rooms,
    price_per_sqm,
)
from config import DATA_CLEANED

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Kirsha — Astana Property Analyzer",
    page_icon="🏢",
    layout="wide",
)

# ── Data loading ───────────────────────────────────────────────────────────────

@st.cache_data(ttl=300)
def load_data() -> pd.DataFrame:
    csv_path = DATA_CLEANED / "listings.csv"
    if not csv_path.exists():
        return pd.DataFrame()
    df = pd.read_csv(csv_path)
    df["price_per_m2"] = price_per_sqm(df)
    if "complex_name" not in df.columns:
        df["complex_name"] = "Unknown"
    else:
        df["complex_name"] = df["complex_name"].fillna("Unknown")
    return df


df_all = load_data()

# ── Sidebar filters ────────────────────────────────────────────────────────────
st.sidebar.title("Filters")

if df_all.empty:
    st.warning(
        "No data found. Run the scraper first:\n\n"
        "```\npython main.py scrape\n```\n\n"
        "Then clean the data:\n\n"
        "```\npython data/cleaner.py\n```"
    )
    st.stop()

# District
districts = ["All"] + sorted(df_all["district"].dropna().unique().tolist())
selected_district = st.sidebar.selectbox("District", districts)

# Rooms
all_rooms = sorted(df_all["rooms"].dropna().unique().astype(int).tolist())
selected_rooms = st.sidebar.multiselect("Rooms", all_rooms, default=all_rooms)

# Price range
price_min_global = int(df_all["price_kzt"].min())
price_max_global = int(df_all["price_kzt"].max())
price_range = st.sidebar.slider(
    "Price (KZT)",
    min_value=price_min_global,
    max_value=price_max_global,
    value=(price_min_global, price_max_global),
    step=1_000_000,
    format="%d ₸",
)

# Area range
area_min_global = float(df_all["area_m2"].min())
area_max_global = float(df_all["area_m2"].max())
area_range = st.sidebar.slider(
    "Area (m²)",
    min_value=area_min_global,
    max_value=area_max_global,
    value=(area_min_global, area_max_global),
    step=5.0,
)

# ── Apply filters ──────────────────────────────────────────────────────────────
df = filter_by_district(df_all, selected_district if selected_district != "All" else None)
df = filter_by_rooms(df, selected_rooms)
df = filter_by_price_range(df, *price_range)
df = filter_by_area(df, *area_range)

# ── Header ─────────────────────────────────────────────────────────────────────
st.title("Astana Property Market — krisha.kz")
st.caption(f"Showing **{len(df):,}** listings after filters (total dataset: {len(df_all):,})")

# ── KPI row ────────────────────────────────────────────────────────────────────
if not df.empty:
    stats = overall_stats(df)
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Listings", f"{stats['total_listings']:,}")
    col2.metric("Median ₸/m²", f"{stats['median_price_per_m2']:,.0f} ₸")
    col3.metric("Mean ₸/m²", f"{stats['mean_price_per_m2']:,.0f} ₸")
    col4.metric("Avg area", f"{stats['mean_area_m2']} m²")
    col5.metric("Price range", f"{stats['min_price'] / 1e6:.1f}M – {stats['max_price'] / 1e6:.0f}M ₸")

st.divider()

# ── Charts row 1 ───────────────────────────────────────────────────────────────
c1, c2 = st.columns(2)

with c1:
    st.subheader("Price/m² distribution")
    fig = px.histogram(
        df.dropna(subset=["price_per_m2"]),
        x="price_per_m2",
        nbins=60,
        labels={"price_per_m2": "₸ per m²"},
        color_discrete_sequence=["#3b82f6"],
    )
    fig.update_layout(bargap=0.05, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

with c2:
    st.subheader("Listings by room count")
    room_counts = df["rooms"].value_counts().sort_index().reset_index()
    room_counts.columns = ["rooms", "count"]
    fig2 = px.bar(
        room_counts,
        x="rooms",
        y="count",
        labels={"rooms": "Rooms", "count": "Listings"},
        color="rooms",
        color_continuous_scale="Blues",
    )
    fig2.update_layout(showlegend=False)
    st.plotly_chart(fig2, use_container_width=True)

# ── Charts row 2 ───────────────────────────────────────────────────────────────
c3, c4 = st.columns(2)

with c3:
    st.subheader("Median price/m² by district")
    dist_stats = compute_price_stats(df, group_by="district")
    if not dist_stats.empty:
        fig3 = px.bar(
            dist_stats,
            x="district",
            y="median",
            error_y=dist_stats["p75"] - dist_stats["median"],
            labels={"district": "District", "median": "Median ₸/m²"},
            color="median",
            color_continuous_scale="RdYlGn",
        )
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("Not enough data to group by district.")

with c4:
    st.subheader("Price vs area scatter")
    fig4 = px.scatter(
        df.dropna(subset=["area_m2", "price_kzt", "rooms"]),
        x="area_m2",
        y="price_kzt",
        color="rooms",
        hover_data=["address", "district", "floor", "total_floors"],
        labels={"area_m2": "Area (m²)", "price_kzt": "Price (₸)", "rooms": "Rooms"},
        opacity=0.65,
    )
    st.plotly_chart(fig4, use_container_width=True)

# ── Price by room count ─────────────────────────────────────────────────────────
st.subheader("Median price & price/m² by room count")
room_stats = price_distribution_by_rooms(df)
if not room_stats.empty:
    fig5 = px.bar(
        room_stats,
        x="rooms",
        y=["median_price", "median_price_per_m2"],
        barmode="group",
        labels={"rooms": "Rooms", "value": "KZT", "variable": "Metric"},
    )
    st.plotly_chart(fig5, use_container_width=True)

# ── District summary table ─────────────────────────────────────────────────────
st.subheader("District summary")
dist_summary = summarize_by_district(df)
if not dist_summary.empty:
    st.dataframe(
        dist_summary.style.format(
            {
                "median_price_kzt": "{:,.0f} ₸",
                "median_price_per_m2": "{:,.0f} ₸",
                "median_area_m2": "{:.1f} m²",
            }
        ),
        use_container_width=True,
    )

# ── Raw data table ─────────────────────────────────────────────────────────────
with st.expander("Raw listings table"):
    st.dataframe(
        df[["id", "address", "district", "rooms", "area_m2", "price_kzt", "price_per_m2", "floor", "total_floors", "url"]]
        .sort_values("price_per_m2"),
        use_container_width=True,
    )

st.caption("Data sourced from krisha.kz. For educational & research purposes only.")
