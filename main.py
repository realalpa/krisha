"""
Entry point for the Kirsha Astana Property Analyzer.

Commands:
    python main.py scrape [--pages N]   Run the scraper
    python main.py clean                Clean raw data
    python main.py stats                Print overall statistics
    python main.py dashboard            Launch Streamlit dashboard
"""

import argparse
import subprocess
import sys


def cmd_scrape(args):
    from scraper import KrishaScraper
    scraper = KrishaScraper()
    if args.complex_id:
        listings = scraper.run_by_complex(complex_id=args.complex_id, max_pages=args.pages)
    else:
        listings = scraper.run(max_pages=args.pages)
    scraper.save(listings)
    print(f"Done — {len(listings)} listings saved.")


def cmd_clean(_args):
    from data.cleaner import load_raw, clean, save
    df = load_raw()
    df = clean(df)
    save(df)


def cmd_stats(_args):
    import pandas as pd
    from analytics.price_stats import overall_stats, price_distribution_by_rooms
    from config import DATA_CLEANED

    csv_path = DATA_CLEANED / "listings.csv"
    if not csv_path.exists():
        print("No cleaned data found. Run `python main.py clean` first.")
        sys.exit(1)
    df = pd.read_csv(csv_path)
    stats = overall_stats(df)
    print("\n=== Overall Statistics ===")
    for k, v in stats.items():
        print(f"  {k}: {v:,}" if isinstance(v, (int, float)) else f"  {k}: {v}")

    print("\n=== By Room Count ===")
    room_stats = price_distribution_by_rooms(df)
    print(room_stats.to_string(index=False))


def cmd_dashboard(_args):
    subprocess.run([sys.executable, "-m", "streamlit", "run", "dashboard/app.py"], check=True)


def main():
    parser = argparse.ArgumentParser(description="Kirsha — Astana Property Analyzer")
    sub = parser.add_subparsers(dest="command")

    p_scrape = sub.add_parser("scrape", help="Scrape krisha.kz listings")
    p_scrape.add_argument("--pages", type=int, default=20, help="Max pages to scrape (default 20)")
    p_scrape.add_argument("--complex-id", type=int, default=None, dest="complex_id",
                          help="Filter by residential complex ID (e.g. Arena Unity)")

    sub.add_parser("clean", help="Clean raw JSON data")
    sub.add_parser("stats", help="Print statistics from cleaned data")
    sub.add_parser("dashboard", help="Launch Streamlit dashboard")

    args = parser.parse_args()

    dispatch = {
        "scrape": cmd_scrape,
        "clean": cmd_clean,
        "stats": cmd_stats,
        "dashboard": cmd_dashboard,
    }

    if args.command not in dispatch:
        parser.print_help()
        sys.exit(1)

    dispatch[args.command](args)


if __name__ == "__main__":
    main()
