"""Shared paths and settings for the Sapphire AI project."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
POWERBI_DIR = DATA_DIR / "powerbi"
DB_PATH = DATA_DIR / "sapphire.duckdb"
SQL_DIR = ROOT / "sql"
OUTBOX_DIR = ROOT / "outbox"
PREVIEW_DIR = ROOT / "docs" / "mockups"

SEED = 20261125
START_DATE = "2025-05-01"
END_DATE = "2026-11-22"   # last complete week ends Sunday 2026-11-22

DISCLAIMER = ("All figures are SIMULATED from a seeded synthetic dataset. "
              "They are not real Sapphire Magazine results.")


def write_table(con, name, df):
    """Create or replace a DuckDB table from a pandas DataFrame."""
    cur = con.cursor()
    cur.register("tmp_df", df)
    cur.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM tmp_df").fetchall()
    cur.unregister("tmp_df")
    cur.close()
