import pandas as pd
from fastapi import FastAPI
from fastapi.testclient import TestClient

from time_day import api as time_day_api
from time_day.analysis import get_time_window, load_mbta_sqlite, parse_hour, query_time_day


# Define helper tests
def test_helpers():
    assert parse_hour('(08:30:00)') == 8
    assert get_time_window(8) == 'Morning Rush (07:00 - 09:59)'
    assert get_time_window(17) == 'Evening Rush (16:00 - 18:59)'
    assert get_time_window(2) == 'Late Night (19:00 - 06:59)'


# Create test for sqlite
def test_sqlite_query(tmp_path):
    # Define CSV and database paths
    csv_path = tmp_path / 'mbta.csv'
    db_path = tmp_path / 'mbta.sqlite'

    # Define table name
    table_name = 'mbta_entries'

    # Create sample data
    sample = pd.DataFrame(
        [
            {
                'service_date': '2026/10/30 04:00:00+00',
                'time_period': '(08:00:00)',
                'route_or_line': 'Red Line',
                'gated_entries': 100.0,
            },
            {
                'service_date': '2026/10/30 04:00:00+00',
                'time_period': '(17:00:00)',
                'route_or_line': 'Red Line',
                'gated_entries': 300.0,
            }
        ]
    )

    # Save as CSV
    sample.to_csv(csv_path, index=False)

    # Ensure data is loaded properly
    assert load_mbta_sqlite(csv_path, db_path, table_name) == 2
    # Get response
    data = query_time_day(db_path, table_name, 'Friday', 'Red Line')
    # Ensure values match up
    assert data['summary']['total_entries'] == 400.0
    assert data['summary']['peak_hour'] == 17


# Test cache
def test_endpoint_cache():
    # Clear cache before test
    time_day_api.CACHE.clear()

    app = FastAPI()
    # Include router
    app.include_router(time_day_api.router)
    client = TestClient(app)

    # First request should populate cache
    r1 = client.get('/time-day/summary', params={'day_of_week': 'Friday'})
    assert r1.status_code == 200
    key = 'time_day:mbta_entries:Friday:All'
    assert key in time_day_api.CACHE

    # Second request should reuse cached timestamp and data
    saved_time_first = time_day_api.CACHE[key][0]
    r2 = client.get('/time-day/summary', params={'day_of_week': 'Friday'})
    saved_time_second = time_day_api.CACHE[key][0]

    assert r2.status_code == 200
    assert r1.json() == r2.json()
    assert saved_time_first == saved_time_second