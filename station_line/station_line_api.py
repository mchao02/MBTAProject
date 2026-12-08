import logging
import sqlite3
import time
import json
from contextlib import closing
from threading import Lock

import pandas as pd
from fastapi import APIRouter, HTTPException

from station_line import station_line_analysis as analysis
from station_line.station_line_load_data import DB_PATH


router = APIRouter(
    prefix="/station-line",
    tags=["station-line"]
)

logger = logging.getLogger(__name__)

CACHE = {}
CACHE_TTL_SECONDS = 600
CACHE_LOCK = Lock()


# Retrieve cached results or execute an analysis function
def cached_query(key, query, *args):

    with CACHE_LOCK:
        if key in CACHE:
            saved_time, result = CACHE[key]

            if time.monotonic() - saved_time < CACHE_TTL_SECONDS:
                logger.info("Cache hit: %s", key)
                return result

            del CACHE[key]

    logger.info("Cache miss: %s", key)

    try:
        with closing(sqlite3.connect(
            DB_PATH.as_uri() + "?mode=ro",
            uri=True
        )) as conn:

            result = query(conn, *args)

            if isinstance(result, pd.DataFrame):
                result = json.loads(
                    result.to_json(orient="records")
                )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Station-line query failed: %s", key)

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve station and line data."
        )

    with CACHE_LOCK:
        CACHE[key] = (time.monotonic(), result)

    return result


# Retrieve all MBTA lines
@router.get("/routes")
def get_routes():

    return {
        "routes": cached_query(
            "routes",
            analysis.route_names
        )
    }


# Top five busiest stations overall
@router.get("/busiest-stations")
def get_busiest_stations():

    return cached_query(
        "busiest-stations",
        analysis.busiest_stations
    )


# Busiest station on each MBTA line
@router.get("/busiest-by-line")
def get_busiest_by_line():

    return cached_query(
        "busiest-by-line",
        analysis.busiest_stations_by_line
    )


# Total passenger entries by line
@router.get("/line-totals")
def get_line_totals():

    return cached_query(
        "line-totals",
        analysis.busiest_lines
    )


# Average passenger entries per station
@router.get("/average-ridership")
def get_average_ridership():

    return cached_query(
        "average-ridership",
        analysis.avg_ridership_by_line
    )


# Validate the selected MBTA line
def validated_rankings(conn, line):

    if line not in analysis.route_names(conn):
        raise HTTPException(
            status_code=400,
            detail="Unknown MBTA line."
        )

    return analysis.station_rankings_by_line(conn, line)


# Station rankings for a selected line
@router.get("/rankings")
def get_rankings(line: str):

    line = line.strip()

    if not line:
        raise HTTPException(
            status_code=400,
            detail="Please select an MBTA line."
        )

    return cached_query(
        f"rankings:{line}",
        validated_rankings,
        line
    )