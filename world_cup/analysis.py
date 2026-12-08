# Medians are used instead of averages so closure days don't drag the numbers down.

import os
import sqlite3
import pandas as pd

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mbta.db")

# fan fest at City Hall Plaza, matches at Gillette Stadium
FAN_FEST_START = "2026-06-12"
FAN_FEST_END = "2026-06-27"
MATCH_DAYS = ["2026-06-13", "2026-06-16", "2026-06-19", "2026-06-23",
              "2026-06-26", "2026-06-29", "2026-07-09"]

DURING_START = "2026-06-12"
DURING_END = "2026-07-09"
AFTER_START = "2026-07-13"
AFTER_END = "2026-08-23"  # before students move back in

CHART_START = "2026-06-11"
CHART_END = "2026-08-23"


def get_station_list(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        "SELECT DISTINCT station_name FROM ridership ORDER BY station_name"
    ).fetchall()
    conn.close()

    stations = []
    for row in rows:
        stations.append(row[0])
    return stations


def get_daily_entries_for_station(station, db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    query = """
        SELECT service_date, SUM(gated_entries) AS entries
        FROM ridership
        WHERE station_name = ?
        GROUP BY service_date
        ORDER BY service_date
    """
    df = pd.read_sql_query(query, conn, params=(station,))
    conn.close()
    return df


def get_daily_entries_for_system(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    query = """
        SELECT service_date, SUM(gated_entries) AS entries
        FROM ridership
        GROUP BY service_date
        ORDER BY service_date
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def rows_between(daily, start, end):
    # dates are stored as "YYYY-MM-DD" text, so comparing strings works
    return daily[(daily["service_date"] >= start) & (daily["service_date"] <= end)]


def median_between(daily, start, end):
    rows = rows_between(daily, start, end)
    if len(rows) == 0:
        return None
    return rows["entries"].median()


def percent_change(new_value, old_value):
    if new_value is None or old_value is None or old_value == 0:
        return None
    return (new_value / old_value - 1) * 100


def round_or_none(value):
    # numpy numbers can't be turned into JSON, so convert to a normal float
    if value is None:
        return None
    return round(float(value), 1)


def compare_to_system(station_pct, system_pct):
    # a difference under 5 percentage points is too small to call
    if station_pct is None or system_pct is None:
        return None
    difference = station_pct - system_pct
    if difference >= 5:
        return "higher"
    if difference <= -5:
        return "lower"
    return "about the same"


def label_period(date):
    if date in MATCH_DAYS:
        return "Match day"
    if FAN_FEST_START <= date <= FAN_FEST_END:
        return "Fan fest"
    if DURING_START <= date <= DURING_END:
        return "World Cup"
    return "Normal"


def get_world_cup_impact(station, db_path=DB_PATH):
    daily = get_daily_entries_for_station(station, db_path)
    if len(daily) == 0:
        return None

    system = get_daily_entries_for_system(db_path)

    during_days = len(rows_between(daily, DURING_START, DURING_END))
    after_days = len(rows_between(daily, AFTER_START, AFTER_END))
    during_total = len(pd.date_range(DURING_START, DURING_END))
    after_total = len(pd.date_range(AFTER_START, AFTER_END))

    # enough data = at least 80% of days in both windows
    enough_data = (during_days >= 0.8 * during_total) and (after_days >= 0.8 * after_total)

    during_median = median_between(daily, DURING_START, DURING_END)
    after_median = median_between(daily, AFTER_START, AFTER_END)
    station_change = percent_change(during_median, after_median)

    system_change = percent_change(
        median_between(system, DURING_START, DURING_END),
        median_between(system, AFTER_START, AFTER_END),
    )

    fan_fest_median = median_between(daily, FAN_FEST_START, FAN_FEST_END)
    fan_fest_change = percent_change(fan_fest_median, after_median)

    system_fan_fest_change = percent_change(
        median_between(system, FAN_FEST_START, FAN_FEST_END),
        median_between(system, AFTER_START, AFTER_END),
    )

    vs_system = None
    fan_fest_vs_system = None
    if enough_data:
        vs_system = compare_to_system(station_change, system_change)
        fan_fest_vs_system = compare_to_system(fan_fest_change, system_fan_fest_change)

    # weekdays only, since weekends are always lower
    world_cup = rows_between(daily, DURING_START, DURING_END).copy()
    world_cup["weekday"] = pd.to_datetime(world_cup["service_date"]).dt.dayofweek
    weekdays = world_cup[world_cup["weekday"] < 5]
    match = weekdays[weekdays["service_date"].isin(MATCH_DAYS)]
    non_match = weekdays[~weekdays["service_date"].isin(MATCH_DAYS)]

    match_median = None
    if len(match) > 0:
        match_median = match["entries"].median()

    non_match_median = None
    if len(non_match) > 0:
        non_match_median = non_match["entries"].median()

    chart_rows = rows_between(daily, CHART_START, CHART_END)
    daily_list = []
    for index, row in chart_rows.iterrows():
        daily_list.append({
            "date": row["service_date"],
            "entries": round_or_none(row["entries"]),
            "period": label_period(row["service_date"]),
        })

    return {
        "station": station,
        "during_median": round_or_none(during_median),
        "after_median": round_or_none(after_median),
        "station_change_pct": round_or_none(station_change),
        "system_change_pct": round_or_none(system_change),
        "vs_system": vs_system,
        "fan_fest_median": round_or_none(fan_fest_median),
        "fan_fest_change_pct": round_or_none(fan_fest_change),
        "system_fan_fest_change_pct": round_or_none(system_fan_fest_change),
        "fan_fest_vs_system": fan_fest_vs_system,
        "match_day_median": round_or_none(match_median),
        "non_match_day_median": round_or_none(non_match_median),
        "match_day_change_pct": round_or_none(percent_change(match_median, non_match_median)),
        "during_days": during_days,
        "during_total_days": during_total,
        "after_days": after_days,
        "after_total_days": after_total,
        "enough_data": bool(enough_data),
        "fan_fest_start": FAN_FEST_START,
        "fan_fest_end": FAN_FEST_END,
        "match_days": MATCH_DAYS,
        "daily": daily_list,
    }


def get_all_stations_heatmap(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    query = """
        SELECT service_date, station_name, SUM(gated_entries) AS entries
        FROM ridership
        WHERE service_date BETWEEN ? AND ?
        GROUP BY service_date, station_name
    """
    daily = pd.read_sql_query(query, conn, params=(CHART_START, CHART_END))
    conn.close()

    daily["weekday"] = pd.to_datetime(daily["service_date"]).dt.dayofweek

    system = get_daily_entries_for_system(db_path)
    system_fan_fest_change = percent_change(
        median_between(system, FAN_FEST_START, FAN_FEST_END),
        median_between(system, AFTER_START, AFTER_END),
    )

    during_total = len(pd.date_range(DURING_START, DURING_END))
    after_total = len(pd.date_range(AFTER_START, AFTER_END))

    rows = []
    ranking = []
    station_list = sorted(daily["station_name"].unique())

    for station in station_list:
        station_days = daily[daily["station_name"] == station]

        # same 80% rule as the station page
        during_days = len(rows_between(station_days, DURING_START, DURING_END))
        after_days = len(rows_between(station_days, AFTER_START, AFTER_END))
        if during_days < 0.8 * during_total or after_days < 0.8 * after_total:
            continue

        after_rows = rows_between(station_days, AFTER_START, AFTER_END)

        # compare to the same weekday so the normal weekend dip doesn't show up
        typical = {}
        for weekday in range(7):
            same_weekday = after_rows[after_rows["weekday"] == weekday]
            if len(same_weekday) > 0:
                typical[weekday] = same_weekday["entries"].median()

        for index, row in station_days.iterrows():
            weekday = row["weekday"]
            if weekday in typical and typical[weekday] > 0:
                rows.append({
                    "station": station,
                    "date": row["service_date"],
                    "entries": round_or_none(row["entries"]),
                    "pct_of_typical": round_or_none(row["entries"] / typical[weekday] * 100),
                })

        fan_fest_change = percent_change(
            median_between(station_days, FAN_FEST_START, FAN_FEST_END),
            median_between(station_days, AFTER_START, AFTER_END),
        )
        ranking.append({
            "station": station,
            "fan_fest_change_pct": round_or_none(fan_fest_change),
            "vs_system": compare_to_system(fan_fest_change, system_fan_fest_change),
        })

    def sort_value(item):
        if item["fan_fest_change_pct"] is None:
            return -1000
        return item["fan_fest_change_pct"]

    ranking = sorted(ranking, key=sort_value, reverse=True)

    station_order = []
    for item in ranking:
        station_order.append(item["station"])

    return {
        "station_order": station_order,
        "rows": rows,
        "ranking": ranking,
        "system_fan_fest_change_pct": round_or_none(system_fan_fest_change),
        "fan_fest_start": FAN_FEST_START,
        "fan_fest_end": FAN_FEST_END,
    }

def get_td_garden_overview(db_path=DB_PATH):
    with sqlite3.connect(db_path) as conn:
        events = pd.read_sql_query(
            "SELECT events, date, category FROM td_garden_events",
            conn,
            parse_dates=["date"],
        )

        totals = pd.read_sql_query(
            """
            SELECT service_date, time_period, SUM(gated_entries) AS gated_entries
            FROM ridership
            WHERE station_name = ?
            GROUP BY service_date, time_period
            """,
            conn,
            params=("North Station",),
            parse_dates=["service_date"],
        )

    event_weekdays = events["date"].dt.dayofweek.unique()
    no_event_dates = totals.loc[
        totals["service_date"].dt.dayofweek.isin(event_weekdays)
        & ~totals["service_date"].isin(events["date"]),
        "service_date",
    ]

    dates_by_line = {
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
    for label, dates in dates_by_line.items():
        matching = totals.loc[totals["service_date"].isin(dates)]
        averages[label] = matching.groupby("time_period")["gated_entries"].mean()

    overview = pd.DataFrame(averages).sort_index().reset_index()
    json_rows = overview.astype(object).where(overview.notna(), None)
    return {"rows": json_rows.to_dict("records")}

def get_td_garden_events(db_path=DB_PATH):
    with sqlite3.connect(db_path) as conn:
        events = pd.read_sql_query(
            "SELECT date, events FROM td_garden_events ORDER BY date, rowid",
            conn,
        )

    events_by_date = events.groupby("date", as_index=False).agg(
        events=("events", " | ".join),
    )

    return {"events": events_by_date.to_dict("records")}

def get_td_garden_comparison(event_date, db_path=DB_PATH):
    with sqlite3.connect(db_path) as conn:
        event_dates = pd.read_sql_query(
            "SELECT DISTINCT date FROM td_garden_events",
            conn,
        )["date"]

        totals = pd.read_sql_query(
            """
            SELECT service_date, time_period, SUM(gated_entries) AS gated_entries
            FROM ridership
            WHERE station_name = ?
            GROUP BY service_date, time_period
            """,
            conn,
            params=("North Station",),
        )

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