import pandas as pd
import streamlit as st

train_data = pd.read_csv("mbta-data.csv")
events = pd.read_csv("td_garden_events.csv")

events_by_date = events.groupby("date").agg(
    events=("events", " | ".join),
    category=("category", lambda values: " | ".join(values.unique())),
)

service_dates = train_data["service_date"].str[:10].str.replace(
    "/", "-", regex=False
)

train_data = train_data.join(
    events_by_date,
    on=service_dates,
    validate="many_to_one",
)
def filter_df(df):
    df = df[df["station_name"] == "North Station"]
    df = df.drop(columns=["stop_id", "ObjectId"])
    return df


data = filter_df(train_data)
north_station_totals = (
    data.groupby(["service_date", "time_period"], as_index=False)["gated_entries"]
    .sum()
)

north_station_totals["date"] = pd.to_datetime(
    north_station_totals["service_date"].str[:10],
    format="%Y/%m/%d",
).dt.date

st.title("TD Garden Events MBTA Data")

st.subheader("Average North Station entries by event type")

calendar = events.assign(date=pd.to_datetime(events["date"]).dt.date)

concert_dates = calendar.loc[calendar["category"].eq("Concert"), "date"]
bruins_dates = calendar.loc[
    calendar["events"].isin(["Bruins", "Bruins (preseason)"]), "date"
]
celtics_dates = calendar.loc[
    calendar["events"].isin(["Celtics", "Celtics (preseason)"]), "date"
]

event_weekdays = {day.weekday() for day in calendar["date"]}
comparison_dates = [
    day
    for day in north_station_totals["date"].unique()
    if day.weekday() in event_weekdays and day not in set(calendar["date"])
]


def average_entries_by_time(dates):
    return (
        north_station_totals.loc[north_station_totals["date"].isin(dates)]
        .groupby("time_period")["gated_entries"]
        .mean()
    )


overview = pd.DataFrame({
    "Concerts": average_entries_by_time(concert_dates),
    "Bruins": average_entries_by_time(bruins_dates),
    "Celtics": average_entries_by_time(celtics_dates),
    "No listed event": average_entries_by_time(comparison_dates),
}).sort_index()

st.line_chart(
    overview,
    y=["Concerts", "Bruins", "Celtics", "No listed event"],
    color=["#377EB8", "#FFB81C", "#007A33", "#808080"],
    x_label="Time of day",
    y_label="Average North Station gated entries",
)

st.caption(
    "Whole-day averages. Bruins and Celtics include preseason games. "
    "October 10 is included in both teams’ averages because both played that day."
)
event_names = events_by_date["events"].to_dict()
available_dates = sorted(north_station_totals["date"].unique())
event_dates = [day for day in available_dates if day.isoformat() in event_names]

if not event_dates:
    st.info("No TD Garden event dates match the North Station data.")
    st.stop()

event_date = st.selectbox(
    "Event date",
    event_dates,
    format_func=lambda day: f"{day:%b %d, %Y} — {event_names[day.isoformat()]}",
)

comparison_dates = [
    day
    for day in available_dates
    if day.weekday() == event_date.weekday()
    and day.isoformat() not in event_names
]

if not comparison_dates:
    st.info("No same-weekday dates without a listed event are available.")
    st.stop()

event_entries = (
    north_station_totals.loc[north_station_totals["date"].eq(event_date)]
    .set_index("time_period")["gated_entries"]
    .rename("Event day")
)

baseline_entries = (
    north_station_totals.loc[north_station_totals["date"].isin(comparison_dates)]
    .groupby("time_period")["gated_entries"]
    .mean()
    .rename("No-event average")
)

comparison = pd.concat([event_entries, baseline_entries], axis=1).sort_index()

st.caption(
    f"Baseline uses {len(comparison_dates)} {event_date:%A}s "
    "with no listed TD Garden event."
)
st.line_chart(comparison, y_label="North Station gated entries")
st.dataframe(comparison)