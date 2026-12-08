from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, User

URL = "/api/v1/dashboard/summary"
RESOURCES = "/api/v1/resources"


def make_resource(client: TestClient, name: str) -> dict:
    response = client.post(
        RESOURCES, json={"name": name, "type_id": 1, "location": "F1", "capacity": 4}
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_summary(db: Session, admin_client: TestClient, user_client: TestClient, regular_user: User):
    a = make_resource(admin_client, "A")
    b = make_resource(admin_client, "B")
    c = make_resource(admin_client, "C")
    make_resource(admin_client, "D")
    admin_client.patch(f"{RESOURCES}/{c['id']}/status", json={"status": "MAINTENANCE"})

    now = datetime.now(timezone.utc)
    hour = now.replace(minute=0, second=0, microsecond=0)
    db.add(
        Booking(
            resource_id=a["id"],
            user_id=regular_user.id,
            title="Ongoing",
            start_time=hour,
            end_time=hour + timedelta(hours=2),
            status=BookingStatus.CONFIRMED,
        )
    )
    db.commit()

    future = hour + timedelta(days=2)
    user_client.post(
        "/api/v1/bookings",
        json={
            "resource_id": b["id"],
            "title": "Mine later",
            "start_time": future.isoformat(),
            "end_time": (future + timedelta(hours=1)).isoformat(),
        },
    )
    admin_client.post(
        "/api/v1/bookings",
        json={
            "resource_id": b["id"],
            "title": "Admin later",
            "start_time": (future + timedelta(hours=2)).isoformat(),
            "end_time": (future + timedelta(hours=3)).isoformat(),
        },
    )

    admin_view = admin_client.get(URL).json()
    assert admin_view["scope"] == "all"
    assert admin_view["resources"] == {
        "total": 4,
        "active": 3,
        "inactive": 0,
        "maintenance": 1,
        "booked_now": 1,
        "available_now": 2,
    }
    assert admin_view["bookings"]["total"] == 3
    assert admin_view["bookings"]["upcoming"] == 3
    assert admin_view["bookings"]["pending"] == 1
    assert [x["title"] for x in admin_view["upcoming_bookings"]] == ["Ongoing", "Mine later", "Admin later"]

    user_view = user_client.get(URL).json()
    assert user_view["scope"] == "mine"
    assert user_view["resources"]["booked_now"] == 1
    assert user_view["bookings"]["total"] == 2
    assert user_view["bookings"]["today"] >= 1
    assert [x["title"] for x in user_view["upcoming_bookings"]] == ["Ongoing", "Mine later"]


def test_requires_login(anon_client: TestClient):
    assert anon_client.get(URL).status_code == 401
