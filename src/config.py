"""Shared paths for the project."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "outputs"
TABLE_DIR = OUT_DIR / "tables"
FIG_DIR = OUT_DIR / "figures"
DB_PATH = OUT_DIR / "delivery.db"


def ensure_dirs() -> None:
    for folder in (DATA_DIR, TABLE_DIR, FIG_DIR):
        folder.mkdir(parents=True, exist_ok=True)
