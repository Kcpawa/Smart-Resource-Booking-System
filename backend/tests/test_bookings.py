from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, User
from tests.conftest import auth_headers, create_user

URL = "/api/v1/bookings"
RESOURCES = "/api/v1/resources"

BASE = (datetime.now(timezone.utc) + timedelta(days=2)).replace(minute=0, second=0, microsecond=0)


def at(hours: float, base: datetime = BASE) -> str:
    return (base + timedelta(hours=hours)).isoformat()


def error_code(response) -> str:
    return response.json()["error"]["code"]


@pytest.fixture
def resource(admin_client: TestClient) -> dict:
    response = admin_client.post(
        RESOURCES, json={"name": "Room A", "type_id": 1, "location": "Floor 1", "capacity": 8}
    )
    assert response.status_code == 201, response.text
    return response.json()


def book(client: TestClient, resource_id: int, start: float = 0, end: float = 1, **extra):
    payload = {"resource_id": resource_id, "title": "Team sync", "start_time": at(start), "end_time": at(end)}
    payload.update(extra)
    return client.post(URL, json=payload)


def booked(client: TestClient, resource_id: int, start: float = 0, end: float = 1, **extra) -> dict:
    response = book(client, resource_id, start, end, **extra)
    assert response.status_code == 201, response.text
    return response.json()


class TestCreate:
    def test_user_booking_starts_pending(self, user_client, resource):
        body = booked(user_client, resource["id"], notes="  ")
        assert body["status"] == "PENDING"
        assert body["resource"]["name"] == "Room A"
        assert body["user"]["email"] == "user@example.com"
        assert body["notes"] is None
        assert body["version"] == 1

    def test_admin_booking_is_confirmed(self, admin_client, resource):
        assert booked(admin_client, resource["id"])["status"] == "CONFIRMED"

    def test_times_are_stored_in_utc(self, user_client, resource):
        ist = timezone(timedelta(hours=5, minutes=30))
        start = BASE.astimezone(ist)
        body = user_client.post(
            URL,
            json={
                "resource_id": resource["id"],
                "title": "IST",
                "start_time": start.isoformat(),
                "end_time": (start + timedelta(hours=1)).isoformat(),
            },
        ).json()
        assert datetime.fromisoformat(body["start_time"]) == BASE

    def test_overlap_rejected(self, user_client, admin_client, resource):
        booked(user_client, resource["id"], 0, 2)
        response = book(admin_client, resource["id"], 1, 3)
        assert response.status_code == 409
        assert error_code(response) == "BOOKING_OVERLAP"
        assert len(response.json()["error"]["details"]["conflicts"]) == 1

    def test_back_to_back_allowed(self, user_client, resource):
        booked(user_client, resource["id"], 0, 1)
        booked(user_client, resource["id"], 1, 2)

    def test_cancelled_booking_frees_slot(self, user_client, resource):
        first = booked(user_client, resource["id"])
        user_client.post(f"{URL}/{first['id']}/cancel", json={})
        booked(user_client, resource["id"])

    def test_other_resource_not_affected(self, admin_client, user_client, resource):
        other = admin_client.post(
            RESOURCES, json={"name": "Room B", "type_id": 1, "location": "F2", "capacity": 4}
        ).json()
        booked(user_client, resource["id"])
        booked(user_client, other["id"])

    @pytest.mark.parametrize(
        ("start", "end", "code"),
        [
            (-50, -49, "BOOKING_IN_PAST"),
            (0.1, 1, "SLOT_MISALIGNED"),
            (0, 13, "INVALID_DURATION"),
            (24 * 100, 24 * 100 + 1, "BOOKING_TOO_FAR_AHEAD"),
        ],
    )
    def test_time_rules(self, user_client, resource, start, end, code):
        response = book(user_client, resource["id"], start, end)
        assert response.status_code == 422
        assert error_code(response) == code

    def test_end_before_start(self, user_client, resource):
        response = book(user_client, resource["id"], 2, 1)
        assert response.status_code == 422
        assert error_code(response) == "VALIDATION_ERROR"

    def test_naive_datetime_rejected(self, user_client, resource):
        response = user_client.post(
            URL,
            json={
                "resource_id": resource["id"],
                "title": "x",
                "start_time": "2030-01-01T10:00:00",
                "end_time": "2030-01-01T11:00:00",
            },
        )
        assert response.status_code == 422

    @pytest.mark.parametrize("status", ["INACTIVE", "MAINTENANCE"])
    def test_unavailable_resource(self, admin_client, user_client, resource, status):
        admin_client.patch(f"{RESOURCES}/{resource['id']}/status", json={"status": status})
        response = book(user_client, resource["id"])
        assert response.status_code == 422
        assert error_code(response) == "RESOURCE_UNAVAILABLE"

    def test_unknown_resource(self, user_client):
        response = book(user_client, 999)
        assert response.status_code == 404
        assert error_code(response) == "RESOURCE_NOT_FOUND"

    def test_requires_login(self, anon_client, resource):
        assert book(anon_client, resource["id"]).status_code == 401


class TestRead:
    def test_users_only_see_their_own(self, db: Session, admin_client, user_client, resource):
        mine = booked(user_client, resource["id"], 0, 1)
        theirs = booked(admin_client, resource["id"], 2, 3)

        listing = user_client.get(URL).json()
        assert [b["id"] for b in listing["items"]] == [mine["id"]]
        assert user_client.get(f"{URL}/{theirs['id']}").status_code == 404
        assert user_client.get(f"{URL}/{theirs['id']}/history").status_code == 404

        assert admin_client.get(URL).json()["total"] == 2
        assert admin_client.get(f"{URL}/{mine['id']}").status_code == 200

    def test_scope_and_filters(self, db: Session, user_client, regular_user: User, resource):
        upcoming = booked(user_client, resource["id"], 0, 1, title="Planning")
        past = Booking(
            resource_id=resource["id"],
            user_id=regular_user.id,
            title="Retro",
            start_time=BASE - timedelta(days=5),
            end_time=BASE - timedelta(days=5) + timedelta(hours=1),
            status=BookingStatus.CONFIRMED,
        )
        db.add(past)
        db.commit()

        def ids(**params):
            return [b["id"] for b in user_client.get(URL, params=params).json()["items"]]

        assert ids(scope="upcoming") == [upcoming["id"]]
        assert ids(scope="past") == [past.id]
        assert ids(status="CONFIRMED") == [past.id]
        assert ids(search="plan") == [upcoming["id"]]
        assert ids(search="room a", sort_order="desc") == [upcoming["id"], past.id]

    def test_admin_filters_by_user(self, db: Session, admin_client, resource):
        other = create_user(db, "other@example.com")
        with TestClient(admin_client.app, headers=auth_headers(other)) as client:
            theirs = booked(client, resource["id"])
        booked(admin_client, resource["id"], 2, 3)
        items = admin_client.get(URL, params={"user_id": other.id}).json()["items"]
        assert [b["id"] for b in items] == [theirs["id"]]
        items = admin_client.get(URL, params={"search": "other@"}).json()["items"]
        assert [b["id"] for b in items] == [theirs["id"]]


class TestUpdate:
    def test_reschedule(self, user_client, resource):
        b = booked(user_client, resource["id"])
        response = user_client.patch(
            f"{URL}/{b['id']}", json={"version": 1, "start_time": at(3), "end_time": at(4)}
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert datetime.fromisoformat(body["start_time"]) == BASE + timedelta(hours=3)
        assert body["version"] == 2

    def test_stale_version(self, user_client, resource):
        b = booked(user_client, resource["id"])
        user_client.patch(f"{URL}/{b['id']}", json={"version": 1, "title": "New"})
        response = user_client.patch(f"{URL}/{b['id']}", json={"version": 1, "title": "Other"})
        assert response.status_code == 409
        assert error_code(response) == "CONCURRENT_MODIFICATION"
        assert response.json()["error"]["details"]["current_version"] == 2

    def test_move_onto_other_booking(self, user_client, resource):
        booked(user_client, resource["id"], 0, 1)
        b = booked(user_client, resource["id"], 2, 3)
        response = user_client.patch(f"{URL}/{b['id']}", json={"version": 1, "start_time": at(0.5)})
        assert response.status_code == 409
        assert error_code(response) == "BOOKING_OVERLAP"

    def test_extend_own_booking_does_not_conflict_with_itself(self, user_client, resource):
        b = booked(user_client, resource["id"], 0, 1)
        response = user_client.patch(f"{URL}/{b['id']}", json={"version": 1, "end_time": at(2)})
        assert response.status_code == 200

    def test_partial_end_before_start(self, user_client, resource):
        b = booked(user_client, resource["id"], 1, 2)
        response = user_client.patch(f"{URL}/{b['id']}", json={"version": 1, "end_time": at(0.5)})
        assert response.status_code == 422
        assert error_code(response) == "INVALID_TIME_RANGE"

    def test_user_reschedule_needs_reapproval(self, admin_client, user_client, resource):
        b = booked(user_client, resource["id"])
        admin_client.post(f"{URL}/{b['id']}/confirm")
        title_only = user_client.patch(f"{URL}/{b['id']}", json={"version": 2, "title": "Renamed"}).json()
        assert title_only["status"] == "CONFIRMED"
        moved = user_client.patch(f"{URL}/{b['id']}", json={"version": 3, "start_time": at(0.25)}).json()
        assert moved["status"] == "PENDING"

    def test_cancelled_not_modifiable(self, user_client, resource):
        b = booked(user_client, resource["id"])
        user_client.post(f"{URL}/{b['id']}/cancel", json={})
        response = user_client.patch(f"{URL}/{b['id']}", json={"version": 2, "title": "x"})
        assert response.status_code == 422
        assert error_code(response) == "BOOKING_NOT_MODIFIABLE"

    def test_null_rejected(self, user_client, resource):
        b = booked(user_client, resource["id"])
        assert user_client.patch(f"{URL}/{b['id']}", json={"version": 1, "title": None}).status_code == 422

    def test_cannot_edit_others(self, admin_client, user_client, resource):
        b = booked(admin_client, resource["id"])
        assert user_client.patch(f"{URL}/{b['id']}", json={"version": 1, "title": "x"}).status_code == 404


class TestStatusChanges:
    def test_confirm(self, admin_client, user_client, resource):
        b = booked(user_client, resource["id"])
        assert user_client.post(f"{URL}/{b['id']}/confirm").status_code == 403
        response = admin_client.post(f"{URL}/{b['id']}/confirm")
        assert response.json()["status"] == "CONFIRMED"
        again = admin_client.post(f"{URL}/{b['id']}/confirm")
        assert again.status_code == 422
        assert error_code(again) == "INVALID_STATUS_TRANSITION"

    def test_cancel(self, user_client, resource):
        b = booked(user_client, resource["id"])
        body = user_client.post(f"{URL}/{b['id']}/cancel", json={"reason": "No longer needed"}).json()
        assert body["status"] == "CANCELLED"
        assert body["cancellation_reason"] == "No longer needed"
        assert body["cancelled_at"] is not None
        again = user_client.post(f"{URL}/{b['id']}/cancel", json={})
        assert error_code(again) == "ALREADY_CANCELLED"

    def test_cannot_cancel_past(self, db: Session, user_client, regular_user, resource):
        past = Booking(
            resource_id=resource["id"],
            user_id=regular_user.id,
            title="Old",
            start_time=BASE - timedelta(days=3),
            end_time=BASE - timedelta(days=3) + timedelta(hours=1),
        )
        db.add(past)
        db.commit()
        response = user_client.post(f"{URL}/{past.id}/cancel", json={})
        assert response.status_code == 422
        assert error_code(response) == "BOOKING_IN_PAST"

    def test_history_trail(self, admin_client, user_client, resource):
        b = booked(user_client, resource["id"])
        user_client.patch(f"{URL}/{b['id']}", json={"version": 1, "title": "Renamed"})
        admin_client.post(f"{URL}/{b['id']}/confirm")
        user_client.post(f"{URL}/{b['id']}/cancel", json={"reason": "Sick"})

        history = user_client.get(f"{URL}/{b['id']}/history").json()
        assert [h["action"] for h in history] == ["CREATED", "UPDATED", "STATUS_CHANGED", "CANCELLED"]
        assert history[1]["changes"] == {"title": {"old": "Team sync", "new": "Renamed"}}
        assert history[2]["changed_by"]["full_name"] == "Admin"
        assert history[3]["note"] == "Sick"


class TestAvailability:
    def test_busy_slots_hide_other_peoples_details(self, admin_client, user_client, resource):
        booked(admin_client, resource["id"], 0, 1, title="Board meeting")
        booked(user_client, resource["id"], 2, 3, title="Mine")
        cancelled = booked(user_client, resource["id"], 4, 5)
        user_client.post(f"{URL}/{cancelled['id']}/cancel", json={})

        params = {"start": at(-1), "end": at(24)}
        body = user_client.get(f"{RESOURCES}/{resource['id']}/availability", params=params).json()
        assert body["slot_minutes"] == 15
        busy = body["busy"]
        assert len(busy) == 2
        assert busy[0]["is_mine"] is False and busy[0]["title"] is None and busy[0]["booked_by"] is None
        assert busy[1]["is_mine"] is True and busy[1]["title"] == "Mine"

        admin_view = admin_client.get(f"{RESOURCES}/{resource['id']}/availability", params=params).json()
        assert admin_view["busy"][1]["booked_by"] == "User"

    def test_range_limits(self, user_client, resource):
        url = f"{RESOURCES}/{resource['id']}/availability"
        too_long = user_client.get(url, params={"start": at(0), "end": at(24 * 40)})
        assert error_code(too_long) == "RANGE_TOO_LARGE"
        assert user_client.get(url, params={"start": at(2), "end": at(1)}).status_code == 422
        assert user_client.get(f"{RESOURCES}/999/availability", params={"start": at(0), "end": at(1)}).status_code == 404
