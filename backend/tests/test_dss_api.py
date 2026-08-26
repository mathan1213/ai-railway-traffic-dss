from fastapi.testclient import TestClient

from backend.api.main import app

client = TestClient(app)


def test_existing_predict_endpoint_still_works():
    response = client.post(
        "/predict",
        json={
            "Type": "Mail/Express",
            "Route_Position": 5,
            "Total_Stations": 21,
            "From_Station": "KOAA",
            "To_Station": "GHY",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert "Risk_Category" in payload
    assert "probabilities" in payload
    assert set(payload["probabilities"]).issubset({"Low", "Medium", "High"})


def test_network_and_train_endpoints_load_demo_data():
    trains = client.get("/trains")
    assert trains.status_code == 200
    trains_data = trains.json()
    assert isinstance(trains_data["trains"], list)
    assert len(trains_data["trains"]) > 0

    network = client.get("/network")
    assert network.status_code == 200
    network_data = network.json()
    assert "stations" in network_data
    assert "tracks" in network_data
    assert "signals" in network_data
    assert "blocks" in network_data
    assert len(network_data["stations"]) > 0


def test_plan_block_endpoints_generate_recommendations_and_alternatives():
    payload = {
        "request_id": "REQ-1001",
        "department": "Engineering",
        "work_type": "Track Maintenance",
        "location": "Section B1",
        "from_station": "KOAA",
        "to_station": "BDC",
        "requested_start": "2026-08-25T10:00:00",
        "requested_end": "2026-08-25T12:00:00",
        "duration": 90,
        "priority": "HIGH",
        "description": "Routine track inspection and fastener check",
    }

    response = client.post("/plan-blocks", json=payload)
    assert response.status_code == 200
    result = response.json()
    assert "request_details" in result
    assert "priority" in result
    assert "corridor_status" in result
    assert "recommendation" in result
    assert "feasible_slots" in result
    assert "suggestions" in result
    assert isinstance(result["suggestions"], list)
    assert len(result["suggestions"]) > 0
    assert result["ml_risk"]["model"] == "XGBoost"
    assert result["movement_simulation"]["engine"] == "SimPy"
    assert result["action_optimization"]["engine"] == "OR-Tools CP-SAT"
    assert len(result["track_analysis"]) == 7
    assert result["track_analysis"][0]["block_id"] == "BLK-1"
    assert result["track_analysis"][0]["block_status"] == "OCCUPIED"
    assert result["track_analysis"][0]["issues"]
    assert sum(item["issue_severity"] != "LOW" for item in result["track_analysis"]) >= 2
    assert result["risk_explanation"]
    assert all("contribution" in item for item in result["risk_explanation"])
    assert len(result["movement_simulation"]["events"]) > 0
    assert sum(option["selected_by_optimizer"] for option in result["suggestions"]) == 1
    allocation = result["allocated_work_window"]
    assert allocation["status"] == "ALLOCATED"
    assert allocation["delay_minutes_added"] == 0
    assert allocation["train_journey_impact"] == "NONE"
    assert allocation["collision_risk"] == "LOW"
    assert "TR-KOAA-BDC" in allocation["checked_route_tracks"]

    invalid = client.post(
        "/plan-blocks",
        json={
            "request_id": "REQ-ERR",
            "department": "Engineering",
            "work_type": "Track Maintenance",
            "location": "Section B1",
            "from_station": "KOAA",
            "to_station": "BDC",
            "requested_start": "2026-08-25T12:00:00",
            "requested_end": "2026-08-25T10:00:00",
            "duration": 90,
            "priority": "HIGH",
            "description": "bad range",
        },
    )
    assert invalid.status_code == 422


def test_algorithm_endpoints_return_calculated_outputs():
    request = {
        "Type": "Mail/Express",
        "Route_Position": 3,
        "Total_Stations": 8,
        "From_Station": "KOAA",
        "To_Station": "GHY",
    }

    explanation = client.post("/explain-risk", json=request)
    assert explanation.status_code == 200
    assert explanation.json()["explanation_engine"].startswith("SHAP")
    assert explanation.json()["explanation"]

    simulation = client.get("/simulation?horizon_minutes=60")
    assert simulation.status_code == 200
    assert simulation.json()["engine"] == "SimPy"
    assert isinstance(simulation.json()["events"], list)
