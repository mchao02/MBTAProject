import logging
import os
import time
from fastapi import APIRouter
from time_day.analysis import load_mbta_sqlite, query_time_day

# Set up logger and router
logger = logging.getLogger("mbta-api")
router = APIRouter(prefix='/time-day', tags=['time-day'])

# In-memory cache with 10 min TTL to match the rest of the API
CACHE = {}
CACHE_TTL_SECONDS = 600


def get_from_cache(key):
    # Return cached result if still within TTL window
    if key in CACHE:
        saved_time, saved_result = CACHE[key]
        if time.monotonic() - saved_time < CACHE_TTL_SECONDS:
            logger.info("Cache hit: %s", key)
            return saved_result
        del CACHE[key]
    logger.info("Cache miss: %s", key)
    return None


def save_to_cache(key, result):
    # Save result with current monotonic timestamp
    CACHE[key] = (time.monotonic(), result)


@router.get('/summary')
def summary(day_of_week='All', route_or_line='All'):
    # Database and source CSV paths
    db_path = 'mbta.sqlite'
    csv_path = 'mbta-data.csv'
    table_name = 'mbta_entries'

    # Include filter parameters in cache key
    key = f'time_day:{table_name}:{day_of_week}:{route_or_line}'
    cached = get_from_cache(key)
    if cached is not None:
        return cached

    # Build sqlite file on first query if missing
    if not os.path.exists(db_path):
        load_mbta_sqlite(csv_path, db_path, table_name)

    # Run query and store result in cache
    data = query_time_day(db_path, table_name, day_of_week, route_or_line)
    save_to_cache(key, data)
    return data