from __future__ import annotations

from fastapi.testclient import TestClient
from tests.conftest import login_as


def test_end_to_end_ride_booking_and_driver_completion(client: TestClient):
    stops = client.get("/api/v1/mobility/stops").json()
    assert len(stops) >= 4
    mg = next(s for s in stops if s["code"] == "MG")
    eng = next(s for s in stops if s["code"] == "ENG")

    # 1. Student requests wheelchair-accessible ride
    student_headers = login_as(client, "student@campus.edu", "Student@123")
    create_resp = client.post(
        "/api/v1/rides",
        headers=student_headers,
        json={
            "origin_stop_id": mg["id"],
            "destination_stop_id": eng["id"],
            "requires_wheelchair": True,
            "notes": "Near south ramp",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    ride_id = create_resp.json()["id"]

    # 2. Background dispatch task runs inside TestClient context -> status becomes assigned
    list_resp = client.get("/api/v1/rides", headers=student_headers)
    assert list_resp.status_code == 200
    ride = next(r for r in list_resp.json() if r["id"] == ride_id)
    assert ride["status"] == "assigned"
    assert ride["assigned_route_code"] == "R1"
    assert ride["estimated_wait_minutes"] is not None

    # 3. Student cannot mark ride completed (RBAC check)
    forbidden = client.patch(
        f"/api/v1/rides/{ride_id}/status",
        headers=student_headers,
        json={"status": "completed"},
    )
    assert forbidden.status_code == 403

    # 4. Driver transitions ride to in_progress -> completed
    driver_headers = login_as(client, "driver@campus.edu", "Driver@123")
    started = client.patch(
        f"/api/v1/rides/{ride_id}/status",
        headers=driver_headers,
        json={"status": "in_progress"},
    )
    assert started.status_code == 200
    assert started.json()["status"] == "in_progress"

    completed = client.patch(
        f"/api/v1/rides/{ride_id}/status",
        headers=driver_headers,
        json={"status": "completed"},
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"


def test_driver_incident_reporting_and_resolution(client: TestClient):
    routes = client.get("/api/v1/mobility/routes").json()
    r2 = next(r for r in routes if r["code"] == "R2")

    driver_headers = login_as(client, "driver@campus.edu", "Driver@123")
    inc = client.post(
        "/api/v1/incidents",
        headers=driver_headers,
        json={
            "route_id": r2["id"],
            "severity": "low",
            "title": "Minor Gate Queue",
            "description": "Temporary queue at North Hostels gate adding 3 minutes.",
            "delay_minutes": 3,
        },
    )
    assert inc.status_code == 201
    inc_id = inc.json()["id"]

    resolved = client.patch(f"/api/v1/incidents/{inc_id}/resolve", headers=driver_headers)
    assert resolved.status_code == 200
    assert resolved.json()["is_active"] is False
