from pathlib import Path
from contextlib import closing
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "mbta-data.csv"
DB_PATH = ROOT / "mbta-data.db"


def load_data():
    df = pd.read_csv(CSV_PATH)

    with closing(sqlite3.connect(DB_PATH)) as conn:
        df.to_sql(
            "station_data",
            conn,
            if_exists="replace",
            index=False
        )

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_station_line "
            "ON station_data (station_name, route_or_line)"
        )

        conn.commit()

    print(f"Loaded {len(df):,} rows into {DB_PATH.name}")


if __name__ == "__main__":
    load_data()