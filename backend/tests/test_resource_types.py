from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models import ResourceType
from tests.conftest import BACKEND_DIR

URL = "/api/v1/resource-types"
RESOURCES = "/api/v1/resources"


def error_code(response) -> str:
    return response.json()["error"]["code"]


def test_seeded_types(db: Session):
    names = {t.id: t.name for t in db.query(ResourceType).all()}
    assert names == {1: "Meeting Room", 2: "Conference Hall", 3: "Workstation", 4: "Equipment", 5: "Other"}


def test_everyone_can_list_with_counts(admin_client, user_client):
    admin_client.post(RESOURCES, json={"name": "Room A", "type_id": 1, "location": "F1", "capacity": 4})
    types = user_client.get(URL).json()
    assert [t["name"] for t in types] == ["Conference Hall", "Equipment", "Meeting Room", "Other", "Workstation"]
    counts = {t["name"]: t["resource_count"] for t in types}
    assert counts["Meeting Room"] == 1 and counts["Other"] == 0


def test_create_use_rename_and_delete(admin_client):
    created = admin_client.post(URL, json={"name": "  Parking Spot ", "icon": "mapPin"})
    assert created.status_code == 201
    type_ = created.json()
    assert type_["name"] == "Parking Spot" and type_["icon"] == "mapPin" and type_["id"] > 5

    resource = admin_client.post(
        RESOURCES, json={"name": "P1", "type_id": type_["id"], "location": "Basement", "capacity": 1}
    ).json()
    assert resource["type"] == {"id": type_["id"], "name": "Parking Spot", "icon": "mapPin"}

    renamed = admin_client.patch(f"{URL}/{type_['id']}", json={"name": "Parking Space"}).json()
    assert renamed["name"] == "Parking Space" and renamed["resource_count"] == 1
    assert admin_client.get(f"{RESOURCES}/{resource['id']}").json()["type"]["name"] == "Parking Space"

    in_use = admin_client.delete(f"{URL}/{type_['id']}")
    assert in_use.status_code == 409
    assert error_code(in_use) == "RESOURCE_TYPE_IN_USE"
    assert in_use.json()["error"]["details"] == {"resource_count": 1}

    admin_client.patch(f"{RESOURCES}/{resource['id']}", json={"type_id": 5})
    assert admin_client.delete(f"{URL}/{type_['id']}").status_code == 204
    assert admin_client.get(f"{URL}/{type_['id']}").status_code == 404


def test_duplicate_name_case_insensitive(admin_client):
    response = admin_client.post(URL, json={"name": "meeting room"})
    assert response.status_code == 409
    assert error_code(response) == "RESOURCE_TYPE_NAME_TAKEN"
    response = admin_client.patch(f"{URL}/2", json={"name": "WORKSTATION"})
    assert error_code(response) == "RESOURCE_TYPE_NAME_TAKEN"


def test_validation(admin_client):
    assert admin_client.post(URL, json={"name": "x"}).status_code == 422
    assert admin_client.post(URL, json={"name": "Lab", "icon": "<svg>"}).status_code == 422


def test_users_cannot_change_types(user_client):
    assert user_client.post(URL, json={"name": "Lab"}).status_code == 403
    assert user_client.patch(f"{URL}/1", json={"name": "Lab"}).status_code == 403
    assert user_client.delete(f"{URL}/5").status_code == 403


def test_resource_with_unknown_type(admin_client):
    response = admin_client.post(RESOURCES, json={"name": "X", "type_id": 99, "location": "F1", "capacity": 1})
    assert response.status_code == 422
    assert error_code(response) == "INVALID_RESOURCE_TYPE"


def test_sort_resources_by_type_name(admin_client):
    for name, type_id in [("A", 3), ("B", 2), ("C", 1)]:
        admin_client.post(RESOURCES, json={"name": name, "type_id": type_id, "location": "F1", "capacity": 1})
    items = admin_client.get(RESOURCES, params={"sort_by": "type"}).json()["items"]
    assert [r["type"]["name"] for r in items] == ["Conference Hall", "Meeting Room", "Workstation"]


def test_migration_0005_preserves_resource_types_both_ways():
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    engine.dispose()
    command.downgrade(cfg, "0004")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO resources (name, type, location, capacity) VALUES "
                    "('Hall', 'CONFERENCE_HALL', 'F1', 50), ('Desk', 'WORKSTATION', 'F2', 1)"
                )
            )
        command.upgrade(cfg, "0005")
        with engine.connect() as conn:
            rows = dict(
                conn.execute(
                    text("SELECT r.name, t.name FROM resources r JOIN resource_types t ON t.id = r.type_id")
                ).all()
            )
        assert rows == {"Hall": "Conference Hall", "Desk": "Workstation"}

        engine.dispose()
        command.downgrade(cfg, "0004")
        with engine.connect() as conn:
            rows = dict(conn.execute(text("SELECT name, type::text FROM resources")).all())
        assert rows == {"Hall": "CONFERENCE_HALL", "Desk": "WORKSTATION"}
    finally:
        engine.dispose()
        command.upgrade(cfg, "head")
