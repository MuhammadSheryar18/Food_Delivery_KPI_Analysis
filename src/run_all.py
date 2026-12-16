"""Run the whole project: python src/run_all.py  (add --regenerate to rebuild the data)."""
import sys

import ab_test
import build_db
import forecast
import generate_data
import report_charts
import summary
from config import DATA_DIR, OUT_DIR, ensure_dirs


def main() -> None:
    ensure_dirs()
    if "--regenerate" in sys.argv or not (DATA_DIR / "orders.csv").exists():
        print("1/6 Generating data")
        generate_data.main()
    print("2/6 Building SQLite database")
    build_db.build_database()
    print("3/6 Running SQL queries")
    build_db.run_queries()
    print("4/6 A/B test")
    ab = ab_test.run_ab_test()
    print("5/6 Forecast")
    fc = forecast.run_forecast()
    print("6/6 Charts and summary")
    report_charts.make_charts()
    summary.write_summary(ab, fc)
    print(f"Done. Read {OUT_DIR / 'summary.md'}")


if __name__ == "__main__":
    main()
