import pandas as pd
import requests
import streamlit as st

# Define days and lines
DAYS = ['All', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
LINES = ['All', 'Red Line', 'Orange Line', 'Blue Line', 'Green Line', 'Silver Line', 'Mattapan Line']


def render_time_day_section():
    # Define API url
    api_url = 'http://127.0.0.1:8000'

    # Create subheader
    st.subheader('Time of Day and Day of Week')
    # Create columns
    c1, c2 = st.columns(2)

    with c1:
        # Put day of week in first column
        day = st.selectbox('Day of Week', DAYS, key='time_day_day')

    with c2:
        # Put line in second column
        line = st.selectbox('Line / Route', LINES, key='time_day_line')

    # Define response
    response = requests.get(f'{api_url}/time-day/summary', params={'day_of_week': day, 'route_or_line': line})
    # Checks if error raised
    response.raise_for_status()
    # Get data
    data = response.json()

    # Get summary data
    summary = data['summary']

    # Get data from summary
    entries = summary['total_entries']
    friday = summary['friday_pct']
    peak_hour = summary['peak_hour']
    peak_mean = summary['peak_hour_mean']

    # Format hour if it's valid
    # Otherwise N/A
    display_hour = f'{peak_hour:02d}:00' if peak_hour is not None else 'N/A'

    # Create 1 column for each metric
    m1, m2, m3, m4 = st.columns(4)

    # Display each metric
    m1.metric('Total Gated Entries', f'{entries:,.0f}')
    m2.metric('Friday Share', f'{friday:,.1f}')
    # Format time as 08:00 or 16:00
    m3.metric('Peak Hour', display_hour)
    m4.metric('Peak Hour Average', f'{peak_mean:,.1f}')

    # Create 2 columns
    left, right = st.columns(2)

    with left:
        # Retrieve window data
        window_df = pd.DataFrame(data['by_window'])
        # If data not empty
        if not window_df.empty:
            # Create bar chart of entries using window as index
            st.bar_chart(window_df.set_index('time_window')['mean_entries'])

    with right:
        # Retrieve day data
        day_df = pd.DataFrame(data['by_day'])
        # If data not empty
        if not day_df.empty:
            # Define day order (Sun-Sat)
            day_order = [DAYS[-1]] + DAYS[1:-1]
            # Categorize values
            day_df['day_of_week'] = pd.Categorical(day_df['day_of_week'], categories=day_order, ordered=True)
            # Sort days
            day_df = day_df.sort_values('day_of_week')
            # Create bar chart of entries by day
            st.bar_chart(day_df.set_index('day_of_week')['total_entries'])

    # Retrieve hourly data
    hour_df = pd.DataFrame(data['by_hour'])
    # If data not empty
    if not hour_df.empty:
        # Format hour as 08:00 or 16:00
        hour_df['hour_value'] = hour_df['hour'].map(lambda h: f'{int(h):02d}:00')
        # Create line chart over time
        st.line_chart(hour_df.set_index('hour_value')['mean_entries'])
