import sqlite3

import pandas as pd

DAY_ORDER = [
    'Monday',
    'Tuesday',
    'Wednesday',
    'Thursday',
    'Friday',
    'Saturday',
    'Sunday'
]

WINDOW_ORDER = [
    'Morning Rush (07:00 - 09:59)',
    'Midday (10:00 - 15:59)',
    'Evening Rush (16:00 - 18:59)',
    'Late Night (19:00 - 06:59)'
]


def parse_hour(time):
    # Clean time
    cleaned = str(time).strip().strip('()')
    # Return reformatted time
    return int(cleaned.split(':')[0])


def get_time_window(hour):
    # Check windows throughout day
    # Return corresponding window
    if 7 <= hour <= 9:
        return WINDOW_ORDER[0]
    if 10 <= hour <= 15:
        return WINDOW_ORDER[1]
    if 16 <= hour <= 18:
        return WINDOW_ORDER[2]
    return WINDOW_ORDER[3]


# Create function to make final grouping summary
# Hide function
def _group_summary(df, col, order=None):
    # Group by specified column
    grouped = df.groupby(col, as_index=False)['gated_entries']
    # Total each group
    total = grouped.agg(total_entries='sum', mean_entries='mean', count='count')

    # If order is not specified
    if order is None:
        # Just sort
        total = total.sort_values(col)
    else:
        # Create categories for each group
        total[col] = pd.Categorical(total[col], categories=order, ordered=True)
        # Sort categories, drop if column is empty
        total = total.sort_values(col).dropna(subset=[col])
        # Convert to string
        total[col] = total[col].astype(str)

    return total


def load_mbta_sqlite(csv_path='mbta-data.csv', db_path='mbta.sqlite', table_name='mbta_entries'):
    df = pd.read_csv(csv_path)
    # Convert to numeric
    df['gated_entries'] = pd.to_numeric(df['gated_entries'], errors='coerce')
    # Drop values NaN in key columns
    df = df.dropna(subset=['service_date', 'time_period', 'gated_entries'])

    # Service date represents 3AM - 2:59 AM, so keep date same
    service_date = pd.to_datetime(df['service_date'], utc=True)
    # Get day of time period
    df['day_of_week'] = service_date.dt.day_name()
    # Get hour of time period
    df['hour'] = df['time_period'].map(parse_hour)
    # Get window of time period
    df['time_window'] = df['hour'].map(get_time_window)
    # Get line of service, clean it
    df['route_or_line'] = df['route_or_line'].astype(str).str.strip()

    # Open sqlite connection
    with sqlite3.connect(db_path) as conn:
        # Load sqlite
        df.to_sql(table_name, conn, if_exists='replace', index=False)

    return len(df)


def query_time_day(db_path='mbta.sqlite', table_name='mbta_entries', day_of_week='All', route_or_line='All'):
    # Open sqlite connection
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query(
            f'SELECT service_date, time_period, route_or_line, gated_entries, day_of_week, hour, time_window FROM {table_name}',
            conn
        )

        # If specific line is provided
        if route_or_line != 'All':
            # Filter by that line
            df = df[df['route_or_line'] == route_or_line]

        # Group entries by day
        by_day = _group_summary(df, 'day_of_week', DAY_ORDER)

        # Filter df by specified day of week
        filtered = df if day_of_week == 'All' else df[df['day_of_week'] == day_of_week]

        # Group entries by window
        by_window = _group_summary(filtered, 'time_window', WINDOW_ORDER)

        # Group entries by hour, default ordering
        by_hour = _group_summary(filtered, 'hour')

        # Sum total entries
        total_entries = float(filtered['gated_entries'].sum())
        # Sum total across days
        days_total = float(by_day['total_entries'].sum())
        # Retrieve Friday data
        friday = by_day.loc[by_day['day_of_week'] == 'Friday', 'total_entries']
        # Sum total across Fridays
        friday_total = float(friday.sum())
        # Calculate Friday proportion in total
        # Add decimals to ensure float not int
        friday_pct = (friday_total / days_total * 100.0) if days_total > 0 else 0.0

        # Define peak hour and entries
        peak_hour = None
        peak_mean = 0.0

        # If hourly data available
        if not by_hour.empty:
            # Get first row (peak)
            peak_row = by_hour.sort_values('mean_entries', ascending=False).iloc[0]
            # Get peak hour and mean
            peak_hour = int(peak_row['hour'])
            peak_mean = float(peak_row['mean_entries'])

        return {
            # Return inputted filters
            'filters': {'day_of_week': day_of_week, 'route_or_line': route_or_line},
            'summary': {
                'total_entries': round(total_entries, 2),
                'friday_pct': round(friday_pct, 2),
                # Peak hour is int
                'peak_hour': peak_hour,
                'peak_hour_mean': round(peak_mean, 2)
            },
            # Return calculations as dicts, each column is a key
            'by_day': by_day.to_dict(orient='records'),
            'by_window': by_window.to_dict(orient='records'),
            'by_hour': by_hour.to_dict(orient='records')
        }
