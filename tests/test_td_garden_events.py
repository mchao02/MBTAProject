from fastapi.testclient import TestClient

import api

client = TestClient(api.app)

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