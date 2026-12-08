# MBTA Ridership Explorer

App for exploring MBTA gated station entries from June 11 to October 31, 2026 using FastAPI, SQLite, and Streamlit.

## How to run it

1. Install the libraries:
```bash
pip install -r requirements.txt fakeredis
```

2. Put `mbta-data.csv` and `td_garden_events.csv` in the main folder.

3. Load the databases:
```bash
python world_cup/load_data.py
python station_line/station_line_load_data.py
```
`mbta.sqlite` is created automatically from `mbta-data.csv` on the first `/time-day/summary` request if it does not exist yet.

4. Start the API:
```bash
uvicorn api:app --reload
```

5. Start Streamlit in a second terminal:
```bash
streamlit run home.py
```

## Tests

```bash
PYTHONPATH=. pytest -v
```

## Caching

- `/time-day/*` caches responses in `fakeredis` keyed by table, day of week, and line with a 300 second TTL (or `POST /time-day/cache/clear` to clear it).
- Other endpoints cache responses in memory with a 600 second TTL keyed by endpoint and query parameters.

## Team contributions

- **Narayan Sajeev**: Time of day and day of week feature (`time_day/`, `pages/1_Time_of_Day.py`) and tests (`tests/test_time_day.py`).
- **Vinay Goenka**: World Cup ridership analysis and heatmap feature (`world_cup/`, `pages/world-cup-visualization.py`, `home.py`, `api.py`) and tests (`world_cup/test_api.py`).
- **Matthew Chao**: TD Garden events feature (`tdGarden_events/`, `pages/3_Sports_Games.py`) and tests (`tests/test_td_garden_events.py`).
- **Prajana Sriram**: Busiest stations and lines feature (`station_line/`, `pages/4_Busiest_Stations.py`) and tests (`tests/test_station_line.py`).