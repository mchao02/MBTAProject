import json
import os
import fakeredis
from fastapi import APIRouter
from time_day.analysis import load_mbta_sqlite, query_time_day

# Define API router
router = APIRouter(prefix='/time-day', tags=['time-day'])

# Define time to load
TTL = 300
# Define cache client
cache_client = fakeredis.FakeRedis()

# Create summary endpoint
@router.get('/summary')
def summary(day_of_week='All', route_or_line='All'):
    # Define paths
    db_path = 'mbta.sqlite'
    csv_path = 'mbta-data.csv'
    table_name = 'mbta_entries'

    # Form cache key
    key = f'time_day:{table_name}:{day_of_week}:{route_or_line}'
    # Get cached value
    cached = cache_client.get(key)
    # Check if cache is empty
    if cached is not None:
        # Load cached value
        output = json.loads(cached)
        # Update tracker variable
        output['cached'] = True
        return output

    # If database doesn't exist
    if not os.path.exists(db_path):
        # Load database
        load_mbta_sqlite(csv_path, db_path, table_name)

    # Get data passing in parameters
    data = query_time_day(db_path, table_name, day_of_week, route_or_line)

    # Update cache with data as JSON
    cache_client.set(key, json.dumps(data), ex=TTL)

    output = dict(data)
    # Update tracker variable
    output['cached'] = False
    return output

# Create endpoint to clear cache
@router.post('/cache/clear')
def clear_cache():
    # Clear cache
    cache_client.flushdb()
    return {'status': 'cleared'}