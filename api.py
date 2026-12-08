# Run with: uvicorn api:app --reload

import time
import logging
from fastapi import FastAPI, HTTPException
from datetime import date
from time_day.api import router as time_day_router

import world_cup.analysis as analysis

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mbta-api")

app = FastAPI(title="MBTA World Cup API")

CACHE = {}
CACHE_TTL_SECONDS = 600


def get_from_cache(key):
    if key in CACHE:
        saved_time, saved_result = CACHE[key]
        if time.time() - saved_time < CACHE_TTL_SECONDS:
            logger.info("Cache hit: %s", key)
            return saved_result
        del CACHE[key]
    logger.info("Cache miss: %s", key)
    return None


def save_to_cache(key, result):
    CACHE[key] = (time.time(), result)


@app.get("/stations")
def get_stations():
    key = "stations"
    cached = get_from_cache(key)
    if cached is not None:
        return cached

    result = {"stations": analysis.get_station_list()}
    save_to_cache(key, result)
    return result


@app.get("/world-cup-impact")
def get_world_cup_impact(station: str):
    station = station.strip()

    if station == "":
        raise HTTPException(status_code=400, detail="Please provide a station name.")

    if station not in analysis.get_station_list():
        raise HTTPException(status_code=400, detail=f"Station '{station}' was not found.")

    key = "world-cup-impact|" + station
    cached = get_from_cache(key)
    if cached is not None:
        return cached

    try:
        result = analysis.get_world_cup_impact(station)
    except Exception as e:
        logger.error("Error calculating impact for %s: %s", station, e)
        raise HTTPException(status_code=500, detail="Something went wrong while calculating the results.")

    if result is None:
        raise HTTPException(status_code=400, detail=f"No data found for '{station}'.")

    save_to_cache(key, result)
    return result


@app.get("/all-stations-heatmap")
def get_all_stations_heatmap():
    key = "all-stations-heatmap"
    cached = get_from_cache(key)
    if cached is not None:
        return cached

    try:
        result = analysis.get_all_stations_heatmap()
    except Exception as e:
        logger.error("Error building heatmap: %s", e)
        raise HTTPException(status_code=500, detail="Something went wrong while building the heatmap.")

    save_to_cache(key, result)
    return result


@app.get("/td-garden/overview")
def get_td_garden_overview():
    cache_key = "td-garden:overview"
    cached = get_from_cache(cache_key)
    if cached is not None:
        return cached

    result = analysis.get_td_garden_overview()
    save_to_cache(cache_key, result)
    return result

@app.get("/td-garden/events")
def get_td_garden_events():
    cache_key = "td-garden:events"
    cached = get_from_cache(cache_key)
    if cached is not None:
        return cached

    result = analysis.get_td_garden_events()
    save_to_cache(cache_key, result)
    return result

@app.get("/td-garden/comparison")
def get_td_garden_comparison(event_date: date):
    date_text = event_date.isoformat()
    cache_key = f"td-garden:comparison:{date_text}"
    cached = get_from_cache(cache_key)
    if cached is not None:
        return cached

    try:
        result = analysis.get_td_garden_comparison(date_text)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    save_to_cache(cache_key, result)
    return result


from station_line.station_line_api import router as station_line_router

app.include_router(station_line_router)
app.include_router(time_day_router)
