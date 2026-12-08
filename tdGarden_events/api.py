import logging
import time
from datetime import date

from fastapi import APIRouter, HTTPException

from tdGarden_events import analysis

logger = logging.getLogger("mbta-api")
router = APIRouter(prefix="/td-garden")

CACHE = {}
CACHE_TTL_SECONDS = 600
VALID_LINES = ("All", "Green Line", "Orange Line")


def get_from_cache(key):
    entry = CACHE.get(key)

    if entry is not None:
        saved_time, saved_result = entry
        if time.monotonic() - saved_time < CACHE_TTL_SECONDS:
            logger.info("Cache hit: %s", key)
            return saved_result

    logger.info("Cache miss: %s", key)
    return None


def save_to_cache(key, result):
    CACHE[key] = (time.monotonic(), result)


@router.get("/overview")
def get_td_garden_overview(line: str = "All"):
    if line not in VALID_LINES:
        raise HTTPException(
            status_code=400,
            detail="Choose All, Green Line, or Orange Line.",
        )

    cache_key = f"td-garden:overview:{line}"
    cached = get_from_cache(cache_key)
    if cached is not None:
        return cached

    result = analysis.get_td_garden_overview(line=line)
    save_to_cache(cache_key, result)
    return result


@router.get("/events")
def get_td_garden_events():
    cache_key = "td-garden:events"
    cached = get_from_cache(cache_key)
    if cached is not None:
        return cached

    result = analysis.get_td_garden_events()
    save_to_cache(cache_key, result)
    return result


@router.get("/comparison")
def get_td_garden_comparison(event_date: date, line: str = "All"):
    if line not in VALID_LINES:
        raise HTTPException(
            status_code=400,
            detail="Choose All, Green Line, or Orange Line.",
        )

    date_text = event_date.isoformat()
    cache_key = f"td-garden:comparison:{date_text}:{line}"
    cached = get_from_cache(cache_key)
    if cached is not None:
        return cached

    try:
        result = analysis.get_td_garden_comparison(date_text, line=line)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    save_to_cache(cache_key, result)
    return result