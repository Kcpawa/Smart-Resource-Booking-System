import threading
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.main import app
from app.models import Booking, User
from tests.conftest import auth_headers, create_user

URL = "/api/v1/bookings"
THREADS = 10


def test_simultaneous_requests_create_one_booking(db: Session, admin_client: TestClient):
    resource = admin_client.post(
        "/api/v1/resources",
        json={"name": "Hot Desk", "type_id": 3, "location": "F1", "capacity": 1},
    ).json()
    users: list[User] = [create_user(db, f"racer{i}@example.com") for i in range(THREADS)]

    start = (datetime.now(timezone.utc) + timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
    barrier = threading.Barrier(THREADS)
    statuses: list[int] = []
    codes: list[str] = []
    lock = threading.Lock()

    def attempt(i: int) -> None:
        with TestClient(app, headers=auth_headers(users[i])) as client:
            payload = {
                "resource_id": resource["id"],
                "title": f"Race {i}",
                "start_time": (start + timedelta(minutes=15 * (i % 2))).isoformat(),
                "end_time": (start + timedelta(hours=1)).isoformat(),
            }
            barrier.wait()
            response = client.post(URL, json=payload)
        with lock:
            statuses.append(response.status_code)
            if response.status_code != 201:
                codes.append(response.json()["error"]["code"])

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(THREADS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert statuses.count(201) == 1, statuses
    assert statuses.count(409) == THREADS - 1, statuses
    assert set(codes) == {"BOOKING_OVERLAP"}
    db.expire_all()
    assert db.scalar(select(func.count()).select_from(Booking)) == 1


def test_concurrent_edits_do_not_overwrite_each_other(admin_client: TestClient):
    resource = admin_client.post(
        "/api/v1/resources",
        json={"name": "Room Z", "type_id": 1, "location": "F1", "capacity": 4},
    ).json()
    start = (datetime.now(timezone.utc) + timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
    booking = admin_client.post(
        URL,
        json={
            "resource_id": resource["id"],
            "title": "Original",
            "start_time": start.isoformat(),
            "end_time": (start + timedelta(hours=1)).isoformat(),
        },
    ).json()

    barrier = threading.Barrier(2)
    statuses: list[int] = []

    def edit(title: str) -> None:
        with TestClient(app, headers=admin_client.headers) as client:
            barrier.wait()
            statuses.append(
                client.patch(f"{URL}/{booking['id']}", json={"version": 1, "title": title}).status_code
            )

    threads = [threading.Thread(target=edit, args=(t,)) for t in ("A", "B")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sorted(statuses) == [200, 409]
