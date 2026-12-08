from fastapi.testclient import TestClient

import api

client = TestClient(api.app)


def test_stations_returns_list():
    response = client.get("/stations")
    assert response.status_code == 200
    assert "Government Center" in response.json()["stations"]


def test_valid_station_returns_results():
    response = client.get("/world-cup-impact", params={"station": "Government Center"})
    assert response.status_code == 200
    data = response.json()
    assert data["station"] == "Government Center"
    assert data["during_median"] > 0
    assert data["after_median"] > 0
    assert len(data["daily"]) > 0


def test_government_center_fan_fest_beat_system():
    response = client.get("/world-cup-impact", params={"station": "Government Center"})
    data = response.json()
    assert data["fan_fest_vs_system"] == "higher"
    assert data["fan_fest_change_pct"] > data["system_fan_fest_change_pct"]


def test_station_with_little_data_gives_no_verdict():
    response = client.get("/world-cup-impact", params={"station": "Longwood"})
    data = response.json()
    assert data["enough_data"] == False
    assert data["vs_system"] is None


def test_unknown_station_returns_400():
    response = client.get("/world-cup-impact", params={"station": "Hogwarts"})
    assert response.status_code == 400


def test_empty_station_returns_400():
    response = client.get("/world-cup-impact", params={"station": "   "})
    assert response.status_code == 400


def test_missing_station_returns_422():
    response = client.get("/world-cup-impact")
    assert response.status_code == 422


def test_repeated_request_uses_cache():
    api.CACHE.clear()
    client.get("/world-cup-impact", params={"station": "South Station"})
    assert "world-cup-impact|South Station" in api.CACHE

    saved_time_first = api.CACHE["world-cup-impact|South Station"][0]
    client.get("/world-cup-impact", params={"station": "South Station"})
    saved_time_second = api.CACHE["world-cup-impact|South Station"][0]

    assert saved_time_first == saved_time_second


def test_heatmap_returns_rows():
    response = client.get("/all-stations-heatmap")
    assert response.status_code == 200
    data = response.json()
    assert len(data["rows"]) > 0
    assert len(data["ranking"]) == len(data["station_order"])


def test_heatmap_skips_low_data_stations():
    response = client.get("/all-stations-heatmap")
    data = response.json()
    assert "Longwood" not in data["station_order"]
    assert "Government Center" in data["station_order"]


def test_heatmap_uses_cache():
    api.CACHE.clear()
    client.get("/all-stations-heatmap")
    assert "all-stations-heatmap" in api.CACHE

def test_td_garden_events_combines_games_on_same_date():
    response = client.get("/td-garden/events")
    assert response.status_code == 200

    october_10 = [
        event
        for event in response.json()["events"]
        if event["date"] == "2026-10-10"
    ]

    assert october_10 == [
        {"date": "2026-10-10", "events": "Bruins | Celtics (preseason)"}
    ]