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