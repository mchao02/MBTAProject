# home.py
# Home page for the MBTA Ridership Explorer. This is the file you run:
#   streamlit run home.py
# (start the API first with: uvicorn api:app --reload)
#
# We use st.navigation to list the pages ourselves. Each teammate's page
# only shows up once its file exists in the pages/ folder.

import os
import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"
APP_FOLDER = os.path.dirname(os.path.abspath(__file__))

st.set_page_config(page_title="MBTA Ridership Explorer", page_icon="🚇", layout="wide")

# ---------- the four visualizations ----------
visualizations = [
    {
        "title": "Time of Day & Day of Week",
        "icon": "🕐",
        "question": "When do people ride? Compare rush hours, weekdays, and weekends like Fridays.",
        "file": "pages/1_Time_of_Day.py",
    },
    {
        "title": "World Cup & July 4th",
        "icon": "⚽",
        "question": "Which stations changed during the World Cup fan fest and match days, and on July 4th?",
        "file": "pages/2_World_Cup_and_July_4th.py",
    },
    {
        "title": "Sports Games and Concerts",
        "icon": "🏟️",
        "question": "How does ridership near stadiums change before, during, and after events at TD Garden?",
        "file": "pages/3_Sports_Games.py",
    },
    {
        "title": "Busiest Stations",
        "icon": "📊",
        "question": "Which stations are the busiest, overall and on each line?",
        "file": "pages/4_Busiest_Stations.py",
    },
]

# make a Streamlit page for every file that exists
for viz in visualizations:
    full_path = os.path.join(APP_FOLDER, viz["file"])
    if os.path.exists(full_path):
        viz["page"] = st.Page(viz["file"], title=viz["title"], icon=viz["icon"])
    else:
        viz["page"] = None


def home():
    st.title("🚇 MBTA Ridership Explorer")
    st.write(
        "Explore how people used the MBTA subway from June to October 2026, using gated entry "
        "(fare gate tap) data for every station. Pick a visualization below or use the sidebar."
    )

    # check if the API is running
    try:
        response = requests.get(API_URL + "/stations", timeout=3)
        if response.status_code == 200:
            station_count = len(response.json()["stations"])
            st.success(f"Connected to the API ({station_count} stations loaded).")
        else:
            st.warning("The API is running but returned an error.")
    except requests.exceptions.ConnectionError:
        st.error("The API is not running. Start it with: uvicorn api:app --reload")

    st.divider()

    # show the cards in a 2 x 2 grid
    row1 = st.columns(2)
    row2 = st.columns(2)
    grid = [row1[0], row1[1], row2[0], row2[1]]

    for i in range(len(visualizations)):
        viz = visualizations[i]
        with grid[i]:
            with st.container(border=True):
                st.subheader(viz["icon"] + " " + viz["title"])
                st.write(viz["question"])
                if viz["page"] is not None:
                    st.page_link(viz["page"], label="Open →")
                else:
                    st.caption("Coming soon")

    st.divider()

    st.subheader("About the data")
    st.write(
        "The data comes from the MBTA's gated station entries dataset (June 11 – October 31, 2026). "
        "Each row counts how many people tapped through the fare gates at a station during a "
        "30-minute period. It does not include exits, buses, or riders boarding at surface "
        "Green Line stops without fare gates."
    )
    st.caption("DS 3500 Final Project · Streamlit + FastAPI + SQLite")


# ---------- build the sidebar and run the selected page ----------
all_pages = [st.Page(home, title="Home", icon="🚇", default=True)]
for viz in visualizations:
    if viz["page"] is not None:
        all_pages.append(viz["page"])

selected_page = st.navigation(all_pages)
selected_page.run()