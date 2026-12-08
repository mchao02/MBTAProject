from fastapi import FastAPI
from fastapi.testclient import TestClient
from station_line import station_line_api as api

app = FastAPI()
app.include_router(api.router)
client = TestClient(app)


# Test 1: Five busiest stations
def test_busiest_stations():
    response = client.get("/station-line/busiest-stations")

    assert response.status_code == 200

    stations = response.json()
    names = set(s["station_name"] for s in stations)

    assert len(names) == 5


# Test 2: Station rankings by line
def test_station_rankings():
    response = client.get(
        "/station-line/rankings",
        params={"line": "Red Line"}
    )

    assert response.status_code == 200

    for station in response.json():
        assert station["route_or_line"] == "Red Line"


# Test 3: Invalid line
def test_invalid_line():
    response = client.get(
        "/station-line/rankings",
        params={"line": "Fake Line"}
    )

    assert response.status_code == 400


# Test 4: Caching
def test_cache():
    api.CACHE.clear()

    first = client.get("/station-line/line-totals")
    cached = api.CACHE["line-totals"]

    second = client.get("/station-line/line-totals")

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()
    assert api.CACHE["line-totals"] is cached
    