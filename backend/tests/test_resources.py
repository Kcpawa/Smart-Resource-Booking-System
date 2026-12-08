from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Booking
from tests.conftest import create_user

URL = "/api/v1/resources"


@pytest.fixture
def client(admin_client: TestClient) -> TestClient:
    return admin_client


def make_resource(client: TestClient, **overrides) -> dict:
    payload = {
        "name": "Room A",
        "type_id": 1,
        "location": "Floor 1",
        "capacity": 8,
        "description": "Projector and whiteboard",
    }
    payload.update(overrides)
    response = client.post(URL, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def error_code(response) -> str:
    return response.json()["error"]["code"]


class TestCreate:
    def test_creates_resource_with_defaults(self, client):
        data = make_resource(client, name="  Board Room  ", description="   ")
        assert data["id"] > 0
        assert data["name"] == "Board Room"
        assert data["description"] is None
        assert data["status"] == "ACTIVE"
        assert data["created_at"] and data["updated_at"]

    @pytest.mark.parametrize(
        ("field", "value"),
        [
            ("capacity", 0),
            ("capacity", -5),
            ("capacity", 10_001),
            ("name", ""),
            ("name", "   "),
            ("name", "x" * 121),
            ("location", ""),
            ("type_id", 0),
        ],
    )
    def test_rejects_invalid_fields(self, client, field, value):
        payload = {"name": "Room", "type_id": 1, "location": "F1", "capacity": 4}
        payload[field] = value
        response = client.post(URL, json=payload)
        assert response.status_code == 422
        assert error_code(response) == "VALIDATION_ERROR"
        assert response.json()["error"]["details"][0]["field"] == field

    def test_rejects_missing_required_fields(self, client):
        response = client.post(URL, json={"name": "Room"})
        assert response.status_code == 422
        fields = {d["field"] for d in response.json()["error"]["details"]}
        assert fields == {"type_id", "location", "capacity"}

    def test_rejects_unknown_fields(self, client):
        response = client.post(
            URL,
            json={"name": "R", "type_id": 5, "location": "F1", "capacity": 1, "colour": "red"},
        )
        assert response.status_code == 422

    def test_duplicate_name_is_case_insensitive(self, client):
        make_resource(client, name="Room A")
        response = client.post(
            URL, json={"name": "room a", "type_id": 5, "location": "F2", "capacity": 2}
        )
        assert response.status_code == 409
        assert error_code(response) == "RESOURCE_NAME_TAKEN"


class TestRead:
    def test_get_by_id(self, client):
        created = make_resource(client)
        response = client.get(f"{URL}/{created['id']}")
        assert response.status_code == 200
        assert response.json() == created

    def test_get_missing_returns_404(self, client):
        response = client.get(f"{URL}/9999")
        assert response.status_code == 404
        assert error_code(response) == "RESOURCE_NOT_FOUND"

    def test_invalid_id_returns_422(self, client):
        assert client.get(f"{URL}/0").status_code == 422
        assert client.get(f"{URL}/abc").status_code == 422


@pytest.fixture
def sample_resources(client):
    make_resource(client, name="Alpha Room", type_id=1, location="Floor 1", capacity=6)
    make_resource(client, name="Grand Hall", type_id=2, location="Ground", capacity=200)
    make_resource(client, name="Desk 12", type_id=3, location="Floor 2", capacity=1)
    make_resource(
        client, name="Beta Room", type_id=1, location="Floor 2", capacity=10,
        status="INACTIVE", description="100% soundproof",
    )


class TestList:
    def test_lists_all_sorted_by_name(self, client, sample_resources):
        body = client.get(URL).json()
        assert body["total"] == 4
        assert [r["name"] for r in body["items"]] == ["Alpha Room", "Beta Room", "Desk 12", "Grand Hall"]

    def test_pagination(self, client, sample_resources):
        body = client.get(URL, params={"page": 2, "page_size": 3}).json()
        assert body["total"] == 4
        assert body["pages"] == 2
        assert body["page"] == 2
        assert [r["name"] for r in body["items"]] == ["Grand Hall"]

    def test_page_beyond_last_returns_empty(self, client, sample_resources):
        body = client.get(URL, params={"page": 10}).json()
        assert body["items"] == [] and body["total"] == 4

    @pytest.mark.parametrize(
        ("params", "expected"),
        [
            ({"search": "room"}, ["Alpha Room", "Beta Room"]),
            ({"search": "FLOOR 2"}, ["Beta Room", "Desk 12"]),
            ({"search": "soundproof"}, ["Beta Room"]),
            ({"search": "100%"}, ["Beta Room"]),
            ({"search": "%"}, ["Beta Room"]),
            ({"type_id": 1}, ["Alpha Room", "Beta Room"]),
            ({"status": "ACTIVE"}, ["Alpha Room", "Desk 12", "Grand Hall"]),
            ({"min_capacity": 10}, ["Beta Room", "Grand Hall"]),
            ({"type_id": 1, "status": "ACTIVE"}, ["Alpha Room"]),
            ({"search": "nothing-matches"}, []),
        ],
    )
    def test_filters(self, client, sample_resources, params, expected):
        body = client.get(URL, params=params).json()
        assert [r["name"] for r in body["items"]] == expected
        assert body["total"] == len(expected)

    def test_sorting(self, client, sample_resources):
        body = client.get(URL, params={"sort_by": "capacity", "sort_order": "desc"}).json()
        assert [r["capacity"] for r in body["items"]] == [200, 10, 6, 1]

    @pytest.mark.parametrize(
        "params",
        [{"page": 0}, {"page_size": 101}, {"sort_by": "password"}, {"type_id": 0}, {"min_capacity": 0}],
    )
    def test_rejects_invalid_query_params(self, client, params):
        response = client.get(URL, params=params)
        assert response.status_code == 422
        assert error_code(response) == "VALIDATION_ERROR"


class TestUpdate:
    def test_partial_update_changes_only_sent_fields(self, client):
        created = make_resource(client)
        response = client.patch(f"{URL}/{created['id']}", json={"capacity": 12})
        assert response.status_code == 200
        body = response.json()
        assert body["capacity"] == 12
        assert body["name"] == created["name"]
        assert body["description"] == created["description"]

    def test_can_clear_description(self, client):
        created = make_resource(client)
        body = client.patch(f"{URL}/{created['id']}", json={"description": None}).json()
        assert body["description"] is None

    def test_rejects_null_for_required_field(self, client):
        created = make_resource(client)
        response = client.patch(f"{URL}/{created['id']}", json={"name": None})
        assert response.status_code == 422

    def test_rename_to_existing_name_conflicts(self, client):
        make_resource(client, name="Room A")
        other = make_resource(client, name="Room B")
        response = client.patch(f"{URL}/{other['id']}", json={"name": "ROOM A"})
        assert response.status_code == 409
        assert error_code(response) == "RESOURCE_NAME_TAKEN"

    def test_can_change_case_of_own_name(self, client):
        created = make_resource(client, name="Room A")
        response = client.patch(f"{URL}/{created['id']}", json={"name": "ROOM A"})
        assert response.status_code == 200
        assert response.json()["name"] == "ROOM A"

    def test_update_missing_returns_404(self, client):
        assert client.patch(f"{URL}/9999", json={"capacity": 3}).status_code == 404


class TestStatus:
    @pytest.mark.parametrize("new_status", ["INACTIVE", "MAINTENANCE", "ACTIVE"])
    def test_set_status(self, client, new_status):
        created = make_resource(client)
        response = client.patch(f"{URL}/{created['id']}/status", json={"status": new_status})
        assert response.status_code == 200
        assert response.json()["status"] == new_status

    def test_disable_then_enable(self, client):
        created = make_resource(client)
        client.patch(f"{URL}/{created['id']}/status", json={"status": "INACTIVE"})
        body = client.patch(f"{URL}/{created['id']}/status", json={"status": "ACTIVE"}).json()
        assert body["status"] == "ACTIVE"

    def test_rejects_invalid_status(self, client):
        created = make_resource(client)
        response = client.patch(f"{URL}/{created['id']}/status", json={"status": "BROKEN"})
        assert response.status_code == 422


class TestDelete:
    def test_delete_unbooked_resource(self, client):
        created = make_resource(client)
        assert client.delete(f"{URL}/{created['id']}").status_code == 204
        assert client.get(f"{URL}/{created['id']}").status_code == 404

    def test_cannot_delete_resource_with_bookings(self, client, db: Session):
        created = make_resource(client)
        user = create_user(db, "booker@example.com")
        start = datetime.now(timezone.utc) + timedelta(days=1)
        db.add(
            Booking(
                resource_id=created["id"], user_id=user.id, title="Sync",
                start_time=start, end_time=start + timedelta(hours=1),
            )
        )
        db.commit()

        response = client.delete(f"{URL}/{created['id']}")
        assert response.status_code == 409
        assert error_code(response) == "RESOURCE_HAS_BOOKINGS"
        assert client.get(f"{URL}/{created['id']}").status_code == 200
