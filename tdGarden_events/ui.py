import pandas as pd
import streamlit as st
import requests


st.title("TD Garden Events MBTA Data")
line_options = {
    "All gated entries": "All",
    "Green Line": "Green Line",
    "Orange Line": "Orange Line",
}

selected_label = st.selectbox("North Station line", list(line_options))
selected_line = line_options[selected_label]

st.subheader("Average North Station entries by event type")

try:
    response = requests.get(
    "http://127.0.0.1:8000/td-garden/overview",
    params={"line": selected_line},
    timeout=10,
)
    response.raise_for_status()

    overview = (
        pd.DataFrame(response.json()["rows"]).set_index("time_period")
        .sort_index()
    )
except requests.RequestException as exc:
    st.error(f"Could not load the TD Garden overview: {exc}")
    st.stop()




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
try:
    response = requests.get(
        "http://127.0.0.1:8000/td-garden/events",
        timeout=10,
    )
    response.raise_for_status()
except requests.RequestException as exc:
    st.error(f"Could not load the TD Garden events: {exc}")
    st.stop()

event_names = {
    option["date"]: option["events"]
    for option in response.json()["events"]
}

event_dates = sorted(pd.Timestamp(day).date() for day in event_names)

if not event_dates:
    st.info("No TD Garden event dates match the North Station data.")
    st.stop()

event_date = st.selectbox(
    "Event date",
    event_dates,
    format_func=lambda day: f"{day:%b %d, %Y} — {event_names[day.isoformat()]}",
)

try:
    response = requests.get(
    "http://127.0.0.1:8000/td-garden/comparison",
    params={
        "event_date": event_date.isoformat(),
        "line": selected_line,
    },
    timeout=10,
)
    response.raise_for_status()
except requests.RequestException as exc:
    st.error(f"Could not load the event comparison: {exc}")
    st.stop()

result = response.json()
comparison = pd.DataFrame(result["rows"]).set_index("time_period")

st.caption(
    f"Baseline uses {result['comparison_day_count']} {event_date:%A}s "
    "with no listed TD Garden event."
)
st.line_chart(comparison, y_label="North Station gated entries")
st.dataframe(comparison)