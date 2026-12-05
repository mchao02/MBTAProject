import requests
import pandas as pd
import altair as alt
import streamlit as st

API_URL = "http://127.0.0.1:8000"

# the heatmap has more than Altair's default limit of 5,000 rows
alt.data_transformers.disable_max_rows()

st.title("⚽ World Cup Station Impact")
st.write(
    "How did each MBTA station's ridership change during the 2026 World Cup in Boston? "
    "Pick a station to compare the World Cup with the weeks after (Jul 13 – Aug 23)."
)


def format_number(value):
    if value is None:
        return "n/a"
    return f"{value:,.0f}"


def format_pct(value):
    if value is None:
        return "n/a"
    return f"{value:+.1f}%"


def delta_text(value, words):
    if value is None:
        return None
    return format_pct(value) + " " + words


def show_comparison(station, period_name, result, station_pct, system_pct):
    text = (
        f"During {period_name}, {station} changed {format_pct(station_pct)} compared with the weeks after, "
        f"while the whole system changed {format_pct(system_pct)}."
    )
    if result == "higher":
        st.success(text + " That's clearly more than the system, so the World Cup likely had a real effect here.")
    elif result == "about the same":
        st.info(text + " That's about the same as the system, so this looks like the normal seasonal pattern.")
    elif result == "lower":
        st.info(text + " That's less than the system, so there's no sign of a World Cup boost here.")


try:
    response = requests.get(API_URL + "/stations", timeout=10)
except requests.exceptions.ConnectionError:
    st.error("Could not connect to the API. Start it with: uvicorn api:app --reload")
    st.stop()

if response.status_code != 200:
    st.error("Could not load the station list.")
    st.stop()

stations = response.json()["stations"]

default_index = 0
if "Government Center" in stations:
    default_index = stations.index("Government Center")

station = st.selectbox("Station", stations, index=default_index)

try:
    response = requests.get(API_URL + "/world-cup-impact", params={"station": station}, timeout=30)
except requests.exceptions.ConnectionError:
    st.error("Could not connect to the API.")
    st.stop()

if response.status_code != 200:
    st.error(response.json()["detail"])
    st.stop()

data = response.json()

if not data["enough_data"]:
    st.warning(
        f"Heads up: {station} only has data for {data['during_days']} of {data['during_total_days']} "
        f"World Cup days and {data['after_days']} of {data['after_total_days']} days after, "
        "so we can't compare it reliably."
    )

st.subheader("Whole World Cup (Jun 12 – Jul 9) vs. after")
col1, col2, col3 = st.columns(3)
col1.metric(
    "Median daily entries during World Cup",
    format_number(data["during_median"]),
    delta_text(data["station_change_pct"], "vs. after"),
)
col2.metric("Median daily entries after", format_number(data["after_median"]))
col3.metric("Whole system change", format_pct(data["system_change_pct"]))
show_comparison(station, "the World Cup", data["vs_system"],
                data["station_change_pct"], data["system_change_pct"])

st.subheader("Fan fest (Jun 12 – 27) vs. after")
col4, col5, col6 = st.columns(3)
col4.metric(
    "Median daily entries during fan fest",
    format_number(data["fan_fest_median"]),
    delta_text(data["fan_fest_change_pct"], "vs. after"),
)
col5.metric("Median daily entries after", format_number(data["after_median"]))
col6.metric("Whole system change", format_pct(data["system_fan_fest_change_pct"]))
show_comparison(station, "the fan fest", data["fan_fest_vs_system"],
                data["fan_fest_change_pct"], data["system_fan_fest_change_pct"])

st.subheader("Daily ridership")

daily = pd.DataFrame(data["daily"])
daily["date"] = pd.to_datetime(daily["date"])

fan_fest = pd.DataFrame({
    "start": [pd.to_datetime(data["fan_fest_start"])],
    "end": [pd.to_datetime(data["fan_fest_end"])],
})
matches = pd.DataFrame({"date": pd.to_datetime(data["match_days"])})

# orange box = fan fest, red dashed lines = match days
shade = alt.Chart(fan_fest).mark_rect(color="orange", opacity=0.15).encode(
    x="start:T",
    x2="end:T",
)
match_lines = alt.Chart(matches).mark_rule(color="red", strokeDash=[4, 4]).encode(
    x="date:T",
)
line = alt.Chart(daily).mark_line(point=True).encode(
    x=alt.X("date:T", title="Date"),
    y=alt.Y("entries:Q", title="Daily gated entries"),
    tooltip=[
        alt.Tooltip("date:T", title="Date"),
        alt.Tooltip("entries:Q", title="Entries", format=",.0f"),
        alt.Tooltip("period:N", title="Period"),
    ],
)

chart = (shade + match_lines + line).properties(height=380)
st.altair_chart(chart)
st.caption("Orange area = FIFA Fan Festival at City Hall Plaza (Jun 12–27). Red dashed lines = Gillette Stadium match days.")

st.subheader("Match days")
st.metric(
    "Median weekday entries on match days",
    format_number(data["match_day_median"]),
    delta_text(data["match_day_change_pct"], "vs. other World Cup weekdays"),
)
st.write(f"Other World Cup weekdays had a median of {format_number(data['non_match_day_median'])}. "
         "Weekends are left out because they are always lower.")

st.caption(
    "How this works: we use the median day instead of the average, so a few closure or holiday days "
    "don't skew the results. A station only counts as 'clearly more' or 'less' than the system if the "
    "difference is at least 5 percentage points. "
    "Limitations: the data starts Jun 11, so there is no 'before' period, and summer ridership changes "
    "on its own, which is why we compare against the whole system. Gated entries only count fare gate "
    "taps (no exits, buses, or riders boarding at surface Green Line stops). Days with no data for a "
    "station are skipped."
)

st.divider()
st.header("All stations")
st.write(
    "Each cell compares one station on one day to a typical same weekday in the weeks after "
    "the World Cup (100 = typical). Red means busier than usual, blue means quieter. "
    "Stations are sorted by how much they grew during the fan fest."
)

try:
    response = requests.get(API_URL + "/all-stations-heatmap", timeout=60)
except requests.exceptions.ConnectionError:
    st.error("Could not connect to the API.")
    st.stop()

if response.status_code != 200:
    st.error(response.json()["detail"])
    st.stop()

heatmap_data = response.json()

tab1, tab2 = st.tabs(["Heatmap", "Fan fest ranking"])

with tab1:
    cells = pd.DataFrame(heatmap_data["rows"])
    cells["date"] = pd.to_datetime(cells["date"])

    heatmap = alt.Chart(cells).mark_rect().encode(
        x=alt.X("monthdate(date):O", title="Date", axis=alt.Axis(labelOverlap=True, labelAngle=-45)),
        y=alt.Y("station:N", sort=heatmap_data["station_order"], title=None),
        color=alt.Color(
            "pct_of_typical:Q",
            title="% of typical",
            scale=alt.Scale(scheme="redblue", reverse=True, domain=[40, 180], domainMid=100, clamp=True),
        ),
        tooltip=[
            alt.Tooltip("station:N", title="Station"),
            alt.Tooltip("date:T", title="Date"),
            alt.Tooltip("entries:Q", title="Entries", format=",.0f"),
            alt.Tooltip("pct_of_typical:Q", title="% of typical", format=".0f"),
        ],
    ).properties(height=len(heatmap_data["station_order"]) * 14)

    st.altair_chart(heatmap)
    st.caption(
        "Fan fest: Jun 12–27. Matches: Jun 13, 16, 19, 23, 26, 29 and Jul 9. "
        "Solid blue blocks that are not around the World Cup are usually closures or shuttle "
        "service (for example the Green Line Medford branch in June and the northern Red Line "
        "in late July), so those stations' numbers are not a World Cup effect. "
        "Stations with less than 80% of days are not shown."
    )

with tab2:
    ranking = pd.DataFrame(heatmap_data["ranking"])
    system_pct = heatmap_data["system_fan_fest_change_pct"]

    bars = alt.Chart(ranking).mark_bar().encode(
        x=alt.X("fan_fest_change_pct:Q", title="Change during fan fest vs. after (%)"),
        y=alt.Y("station:N", sort=heatmap_data["station_order"], title=None),
        color=alt.Color(
            "vs_system:N",
            title="Compared with system",
            scale=alt.Scale(
                domain=["higher", "about the same", "lower"],
                range=["#2e7d32", "#9e9e9e", "#c62828"],
            ),
        ),
        tooltip=[
            alt.Tooltip("station:N", title="Station"),
            alt.Tooltip("fan_fest_change_pct:Q", title="Change (%)", format="+.1f"),
            alt.Tooltip("vs_system:N", title="Compared with system"),
        ],
    )
    system_line = alt.Chart(pd.DataFrame({"x": [system_pct]})).mark_rule(
        color="gray", strokeDash=[4, 4]
    ).encode(x="x:Q")

    st.altair_chart((bars + system_line).properties(height=len(ranking) * 14))
    st.caption(
        f"Dashed line = whole system ({format_pct(system_pct)}). Red means the station grew less "
        "than the system, not necessarily that it went down."
    )