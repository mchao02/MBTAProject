import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parents[1] / "world_cup" / "mbta.db"


def get_north_station_totals(conn, line):
    """Sum gated entries by service date and half-hour."""
    return pd.read_sql_query(
        """
        SELECT service_date, time_period, SUM(gated_entries) AS gated_entries
        FROM ridership
        WHERE station_name = ?
          AND (? = 'All' OR route_or_line = ?)
        GROUP BY service_date, time_period
        """,
        conn,
        params=("North Station", line, line),
    )


def get_td_garden_overview(db_path=DB_PATH, line="All"):
    with closing(sqlite3.connect(db_path)) as conn:
        events = pd.read_sql_query(
            "SELECT events, date, category FROM td_garden_events",
            conn,
            parse_dates=["date"],
        )
        totals = get_north_station_totals(conn, line)

    totals["service_date"] = pd.to_datetime(totals["service_date"])
    event_weekdays = events["date"].dt.dayofweek.unique()

    no_event_dates = totals.loc[
        totals["service_date"].dt.dayofweek.isin(event_weekdays)
        & ~totals["service_date"].isin(events["date"]),
        "service_date",
    ]

    dates_by_category = {
        "Concerts": events.loc[events["category"].eq("Concert"), "date"],
        "Bruins": events.loc[
            events["events"].isin(["Bruins", "Bruins (preseason)"]), "date"
        ],
        "Celtics": events.loc[
            events["events"].isin(["Celtics", "Celtics (preseason)"]), "date"
        ],
        "No listed event": no_event_dates,
    }

    averages = {}
    for label, dates in dates_by_category.items():
        matching = totals.loc[totals["service_date"].isin(dates)]
        averages[label] = matching.groupby("time_period")["gated_entries"].mean()

    overview = pd.DataFrame(averages).sort_index().reset_index()
    json_rows = overview.astype(object).where(overview.notna(), None)
    return {"rows": json_rows.to_dict("records")}


def get_td_garden_events(db_path=DB_PATH):
    with closing(sqlite3.connect(db_path)) as conn:
        events = pd.read_sql_query(
            "SELECT date, events FROM td_garden_events ORDER BY date, rowid",
            conn,
        )

    events_by_date = events.groupby("date", as_index=False).agg(
        events=("events", " | ".join),
    )
    return {"events": events_by_date.to_dict("records")}


def get_td_garden_comparison(event_date, db_path=DB_PATH, line="All"):
    with closing(sqlite3.connect(db_path)) as conn:
        event_dates = pd.read_sql_query(
            "SELECT DISTINCT date FROM td_garden_events",
            conn,
        )["date"]
        totals = get_north_station_totals(conn, line)

    if event_date not in set(event_dates):
        raise ValueError("No TD Garden event is listed for that date.")

    selected = totals.loc[totals["service_date"].eq(event_date)]
    if selected.empty:
        raise ValueError("No North Station data is available for that date.")

    weekdays = pd.to_datetime(totals["service_date"]).dt.dayofweek
    baseline = totals.loc[
        weekdays.eq(pd.Timestamp(event_date).dayofweek)
        & ~totals["service_date"].isin(event_dates)
    ]
    if baseline.empty:
        raise ValueError("No same-weekday dates without a listed event are available.")

    event_entries = selected.set_index("time_period")["gated_entries"]
    baseline_entries = baseline.groupby("time_period")["gated_entries"].mean()

    comparison = pd.concat(
        [
            event_entries.rename("Event day"),
            baseline_entries.rename("No-event average"),
        ],
        axis=1,
    ).sort_index().reset_index()

    json_rows = comparison.astype(object).where(comparison.notna(), None)
    return {
        "rows": json_rows.to_dict("records"),
        "comparison_day_count": int(baseline["service_date"].nunique()),
    }