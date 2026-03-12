import logging
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from invoice import fetch_usage_csv, load_usage_csv

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    invoices_dir = Path("invoices")
    csv_data_dir = Path("csv_data")
    csv_data_dir.mkdir(exist_ok=True)

    for pdf_path in sorted(invoices_dir.glob("*.pdf")):
        out_path = csv_data_dir / (pdf_path.stem + ".csv")
        if out_path.exists():
            logger.info("Skipping %s (already exists)", out_path)
            continue
        logger.info("Processing %s", pdf_path)
        csv = fetch_usage_csv(pdf_path)
        out_path.write_text(csv, encoding="utf-8")
        logger.info("Wrote %s", out_path)


def project_stats():
    csv_data_dir = Path("csv_data")
    # {year: {project: total}}
    totals: dict[int, dict[str, Decimal]] = defaultdict(lambda: defaultdict(Decimal))

    for csv_path in sorted(csv_data_dir.glob("*.csv")):
        for row in load_usage_csv(csv_path):
            year = date.fromisoformat(row["from"]).year
            project = row["grouping"]
            total = Decimal(row["total"].lstrip("€").strip())
            totals[year][project] += total

    all_years_total = Decimal(0)
    for year in sorted(totals):
        print(f"=== {year} ===".center(51, "="))
        print(f"{'Project':<40} {'Total':>10}")
        print("-" * 51)
        year_total = Decimal(0)
        for project, total in sorted(totals[year].items()):
            print(f"{project:<40} {'€ ' + str(total):>10}")
            year_total += total
        print("-" * 51)
        print(f"{'TOTAL':<40} {'€ ' + str(year_total):>10}")
        print()
        all_years_total += year_total

    print("=" * 51)
    print(f"{'TOTAL (all years)':<40} {'€ ' + str(all_years_total):>10}")


if __name__ == "__main__":
    main()
