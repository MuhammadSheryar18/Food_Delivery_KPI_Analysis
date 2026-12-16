"""Load the CSVs into SQLite and run every query in sql/, saving results to outputs/tables/."""
import sqlite3
from contextlib import closing

import pandas as pd

from config import DATA_DIR, DB_PATH, SQL_DIR, TABLE_DIR, ensure_dirs

TABLES = {
    "orders": "orders.csv",
    "budget": "budget.csv",
    "courier_experiment": "courier_experiment.csv",
}


def connect() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def build_database() -> None:
    ensure_dirs()
    if DB_PATH.exists():
        DB_PATH.unlink()
    with closing(connect()) as con:
        for table, file_name in TABLES.items():
            df = pd.read_csv(DATA_DIR / file_name)
            df.to_sql(table, con, index=False, chunksize=50_000)
            print(f"  loaded {table}: {len(df):,} rows")
        con.executescript(
            "CREATE INDEX idx_orders_date_city ON orders(order_date, city);"
            "CREATE INDEX idx_orders_courier ON orders(courier_id);"
        )
        con.commit()


def run_queries() -> None:
    with closing(connect()) as con:
        for path in sorted(SQL_DIR.glob("*.sql")):
            sql = path.read_text(encoding="utf-8")
            if path.stem.startswith("00_"):
                con.executescript(sql)
                con.commit()
                print(f"  {path.name}: views created")
                continue
            result = pd.read_sql_query(sql, con)
            result.to_csv(TABLE_DIR / f"{path.stem}.csv", index=False)
            print(f"  {path.name}: {len(result):,} rows")


if __name__ == "__main__":
    build_database()
    run_queries()
