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

event_entries = comparison["Event day"].dropna()
if not event_entries.empty:
    peak_entries = event_entries.max()
    entry_count = f"{peak_entries:,.2f}".rstrip("0").rstrip(".")

    for time_period in event_entries.index[event_entries.eq(peak_entries)]:
        start = pd.to_datetime(time_period, format="%H:%M:%S")
        peak_time = start.strftime("%I:%M %p").lstrip("0")
        st.markdown(
            f"**Busiest half-hour starting at {peak_time}** · {entry_count} gated entries"
        )

        usual_entries = comparison.at[time_period, "No-event average"]
        extra_entries = "N/A"
        percent_vs_usual = "N/A"
        if pd.notna(usual_entries):
            difference = peak_entries - usual_entries
            extra_entries = f"{difference:+,.2f}".rstrip("0").rstrip(".")
            if usual_entries > 0:
                percent_vs_usual = f"{difference / usual_entries:+.1%}"

        extra_metric, percent_metric = st.columns(2)
        extra_metric.metric("Extra gated entries at the peak", extra_entries)
        percent_metric.metric("Percent vs. usual at the peak", percent_vs_usual)
