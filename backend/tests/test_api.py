from fastapi.testclient import TestClient
from app import app
from datetime import datetime, timedelta, date

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["ok"] == True

def test_availability_and_booking():
    # Get providers
    providers = client.get("/providers").json()
    assert providers, "No providers seeded"
    pid = providers[0]["id"]
    branch_id = providers[0]["branch_id"]
    # Availability tomorrow
    tomorrow = (datetime.utcnow() + timedelta(days=1)).date().isoformat()
    r = client.post("/availability", json={
        "provider_id": pid, "date": tomorrow, "duration_min": 20
    })
    assert r.status_code == 200
    slots = r.json()
    assert len(slots) > 0
    slot = slots[0]
    # Book it
    r2 = client.post("/booking", json={
        "user_name":"Test User","phone":"+910000000000",
        "provider_id": pid, "branch_id": branch_id,
        "start": slot["start"], "duration_min": 20
    })
    assert r2.status_code == 200
    booking_id = r2.json()["id"]
    # Cancel it
    r3 = client.post("/cancel", json={"id": booking_id})
    assert r3.status_code == 200
