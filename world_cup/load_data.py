# Run once before starting the API: python load_data.py

import sqlite3
import pandas as pd
import os

FOLDER = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(FOLDER, "..", "mbta-data.csv")
DB_PATH = os.path.join(FOLDER, "mbta.db")
EVENTS_CSV_PATH = "td_garden_events.csv"


def clean_data(df):
    df = df[["service_date", "time_period", "station_name", "route_or_line", "gated_entries"]].copy()

    df = df.dropna(subset=["station_name", "gated_entries"])

    df["service_date"] = df["service_date"].str[:10].str.replace("/", "-")

    df["time_period"] = df["time_period"].str.strip("()")

    df["station_name"] = df["station_name"].str.strip()

    df = df[df["gated_entries"] >= 0]

    return df


def load_to_database(df, events):
    conn = sqlite3.connect(DB_PATH)
    df.to_sql("ridership", conn, if_exists="replace", index=False)
    events.to_sql("td_garden_events", conn, if_exists="replace", index=False)

    conn.execute("CREATE INDEX IF NOT EXISTS idx_station ON ridership (station_name)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_date ON ridership (service_date)")
    conn.commit()
    conn.close()


if __name__ == "__main__":
    raw = pd.read_csv(CSV_PATH)
    print("Rows in CSV:", len(raw))

    cleaned = clean_data(raw)
    print("Rows after cleaning:", len(cleaned))

    events = pd.read_csv(EVENTS_CSV_PATH)
    load_to_database(cleaned, events)

    print("TD Garden events loaded:", len(events))
    print("Saved to", DB_PATH)