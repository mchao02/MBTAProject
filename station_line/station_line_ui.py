import pandas as pd
import altair as alt
import sqlite3
import streamlit as st

from station_line.station_line_analysis import (
    busiest_stations,
    busiest_stations_by_line,
    busiest_lines,
    avg_ridership_by_line,
    station_rankings_by_line,
    route_names
)

conn = sqlite3.connect("mbta-data.db")

st.title("MBTA Station and Line Ridership Analysis")

st.write(
    "Explore the busiest MBTA stations, compare ridership "
    "across lines, and view station rankings for individual lines."
)

# Visualization 1: Top 5 busiest stations and breakdown by line

top_stations = busiest_stations(conn)

top_stations_chart = alt.Chart(top_stations).mark_bar().encode(
    x=alt.X(
        "sum(total_entries):Q",
        title="Total Passenger Entries",
        stack="zero"
    ),
    y=alt.Y(
        "station_name:N",
        title="Station",
        sort="-x"
    ),
    color=alt.Color(
        "route_or_line:N",
        title="MBTA Line",
        scale=alt.Scale(
            domain=["Red Line", "Orange Line", "Green Line",
                    "Blue Line", "Silver Line", "Mattapan Line"],
            range=["#DA291C", "#ED8B00", "#00843D",
                   "#003DA5", "#7C878E", "#FFAE42"]
        )
    ),
    tooltip=["station_name", "route_or_line", "sum(total_entries):Q"]
).properties(
    title="Top 5 Busiest MBTA Stations",
    width=650,
    height=350
)

st.altair_chart(top_stations_chart)


# Visualization 2: The busiest station on each line ordered from most to least

top_stations_by_line = busiest_stations_by_line(conn)

top_stations_by_line_chart = alt.Chart(top_stations_by_line).mark_bar().encode(
    x=alt.X("total_entries:Q", title="Total Passenger Entries"),
    y=alt.Y("route_or_line:N", sort="-x", title="MBTA Line"),
    color=alt.Color(
        "route_or_line:N",
        title="MBTA Line",
        scale=alt.Scale(
            domain=["Red Line", "Orange Line", "Green Line",
                    "Blue Line", "Silver Line", "Mattapan Line"],
            range=["#DA291C", "#ED8B00", "#00843D",
                   "#003DA5", "#7C878E", "#FFAE42"]
        )
    ),
    tooltip=["station_name", "route_or_line", "total_entries:Q"]
).properties(
    title="Busiest Station on Each MBTA Line",
    width=650,
    height=350
)

st.altair_chart(top_stations_by_line_chart)


# Visualization 3: Total passenger entries by MBTA line

overall_busiest_lines = busiest_lines(conn)

overall_busiest_lines_chart = alt.Chart(overall_busiest_lines).mark_bar().encode(
    x=alt.X("route_or_line:N", sort="-y", title="MBTA Line"),
    y=alt.Y("total_entries:Q", title="Total Passenger Entries"),
    color=alt.Color(
        "route_or_line:N",
        title="MBTA Line",
        scale=alt.Scale(
            domain=["Red Line", "Orange Line", "Green Line",
                    "Blue Line", "Silver Line", "Mattapan Line"],
            range=["#DA291C", "#ED8B00", "#00843D",
                   "#003DA5", "#7C878E", "#FFAE42"]
        )
    ),
    tooltip=["route_or_line", "total_entries:Q"]
).properties(
    title="Total Passenger Entries by MBTA Line",
    width=650,
    height=350
)

st.altair_chart(overall_busiest_lines_chart)


# Visualization 4: Average passenger entries per station by line

avg_ridership = avg_ridership_by_line(conn)

avg_ridership_chart = alt.Chart(avg_ridership).mark_bar().encode(
    x=alt.X("route_or_line:N", sort="-y", title="MBTA Line"),
    y=alt.Y("avg_ridership:Q", title="Average Passenger Entries per Station"),
    color=alt.Color(
        "route_or_line:N",
        title="MBTA Line",
        scale=alt.Scale(
            domain=["Red Line", "Orange Line", "Green Line",
                    "Blue Line", "Silver Line", "Mattapan Line"],
            range=["#DA291C", "#ED8B00", "#00843D",
                   "#003DA5", "#7C878E", "#FFAE42"]
        )
    ),
    tooltip=["route_or_line", "station_count:Q",
             "total_entries:Q", "avg_ridership:Q"]
).properties(
    title="Average Passenger Entries per Station by MBTA Line",
    width=650,
    height=350
)

st.altair_chart(avg_ridership_chart)


# Visualization 5: Top 10 busiest stations on a selected MBTA line

routes = route_names(conn)

selected_line = st.selectbox(
    "Select an MBTA Line",
    routes
)

station_rankings = station_rankings_by_line(conn, selected_line)
station_rankings = station_rankings.head(10)

station_rankings_chart = alt.Chart(station_rankings).mark_bar().encode(
    x=alt.X("total_entries:Q", title="Total Passenger Entries"),
    y=alt.Y("station_name:N", sort="-x", title="Station"),
    color=alt.Color(
        "route_or_line:N",
        title="MBTA Line",
        scale=alt.Scale(
            domain=["Red Line", "Orange Line", "Green Line",
                    "Blue Line", "Silver Line", "Mattapan Line"],
            range=["#DA291C", "#ED8B00", "#00843D",
                   "#003DA5", "#7C878E", "#FFAE42"]
        )
    ),
    tooltip=["station_name", "route_or_line", "total_entries:Q"]
).properties(
    title=f"Top {len(station_rankings)} Busiest Stations on the {selected_line}",
    width=650,
    height=350
)

st.altair_chart(station_rankings_chart)

conn.close()