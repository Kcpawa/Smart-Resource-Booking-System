import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models import Role, User
from tests.conftest import BACKEND_DIR, auth_headers, create_user


def test_roles_are_seeded(db: Session):
    roles = {r.name: r.id for r in db.query(Role).all()}
    assert roles == {"ADMIN": 1, "USER": 2}


def test_registered_user_gets_user_role(anon_client, db: Session):
    response = anon_client.post(
        "/api/v1/auth/register",
        json={"full_name": "Jane Doe", "email": "jane@example.com", "password": "Secret123"},
    )
    assert response.json()["role"] == "USER"
    user = db.get(User, response.json()["id"])
    assert user.role_id == 2 and user.role.name == "USER"


def test_admin_role_exposed_in_api(admin_client):
    assert admin_client.get("/api/v1/auth/me").json()["role"] == "ADMIN"


def test_role_id_must_reference_existing_role(db: Session):
    user = create_user(db, "x@example.com")
    with pytest.raises(IntegrityError) as exc:
        db.execute(text("UPDATE users SET role_id = 99 WHERE id = :id"), {"id": user.id})
        db.flush()
    assert exc.value.orig.diag.constraint_name == "fk_users_role_id_roles"
    db.rollback()


def test_role_in_use_cannot_be_deleted(db: Session):
    create_user(db, "x@example.com")
    with pytest.raises(IntegrityError):
        db.execute(text("DELETE FROM roles WHERE name = 'USER'"))
        db.flush()
    db.rollback()


def test_migration_0003_preserves_existing_roles_both_ways():
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    engine.dispose()
    command.downgrade(cfg, "0002")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO users (full_name, email, password_hash, role) VALUES "
                    "('A', 'a@example.com', 'x', 'ADMIN'), ('U', 'u@example.com', 'x', 'USER')"
                )
            )
        command.upgrade(cfg, "0003")
        with engine.connect() as conn:
            rows = dict(
                conn.execute(
                    text("SELECT u.email, r.name FROM users u JOIN roles r ON r.id = u.role_id")
                ).all()
            )
        assert rows == {"a@example.com": "ADMIN", "u@example.com": "USER"}

        engine.dispose()
        command.downgrade(cfg, "0002")
        with engine.connect() as conn:
            rows = dict(conn.execute(text("SELECT email, role::text FROM users")).all())
        assert rows == {"a@example.com": "ADMIN", "u@example.com": "USER"}
    finally:
        engine.dispose()
        command.upgrade(cfg, "head")


ROLES = "/api/v1/roles"


class TestRolesApi:
    def test_requires_admin(self, user_client, anon_client):
        assert user_client.get(ROLES).status_code == 403
        assert anon_client.get(ROLES).status_code == 401

    def test_list_with_user_counts(self, admin_client, regular_user):
        roles = {r["name"]: r for r in admin_client.get(ROLES).json()}
        assert roles["ADMIN"]["user_count"] == 1 and roles["ADMIN"]["is_system"] is True
        assert roles["USER"]["user_count"] == 1 and roles["USER"]["is_system"] is True

    def test_create_normalizes_name(self, admin_client):
        response = admin_client.post(ROLES, json={"name": "  front desk "})
        assert response.status_code == 201
        body = response.json()
        assert body["name"] == "FRONT_DESK"
        assert body["is_system"] is False and body["user_count"] == 0
        assert body["id"] > 2

    @pytest.mark.parametrize("name", ["", "A", "1ST", "bad!name", "x" * 51])
    def test_invalid_names(self, admin_client, name):
        assert admin_client.post(ROLES, json={"name": name}).status_code == 422

    def test_duplicate_name(self, admin_client):
        admin_client.post(ROLES, json={"name": "manager"})
        response = admin_client.post(ROLES, json={"name": "MANAGER"})
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "ROLE_NAME_TAKEN"

    def test_rename_custom_role(self, admin_client):
        role = admin_client.post(ROLES, json={"name": "manager"}).json()
        response = admin_client.patch(f"{ROLES}/{role['id']}", json={"name": "team lead"})
        assert response.status_code == 200 and response.json()["name"] == "TEAM_LEAD"

    @pytest.mark.parametrize("role_id", [1, 2])
    def test_system_roles_protected(self, admin_client, role_id):
        rename = admin_client.patch(f"{ROLES}/{role_id}", json={"name": "SOMETHING"})
        delete = admin_client.delete(f"{ROLES}/{role_id}")
        assert rename.status_code == delete.status_code == 422
        assert rename.json()["error"]["code"] == "SYSTEM_ROLE"

    def test_custom_role_assignable_and_has_user_access(self, admin_client, anon_client, regular_user):
        role = admin_client.post(ROLES, json={"name": "manager"}).json()
        updated = admin_client.patch(f"/api/v1/users/{regular_user.id}", json={"role_id": role["id"]})
        assert updated.json()["role"] == "MANAGER"
        headers = auth_headers(regular_user)
        assert anon_client.get("/api/v1/auth/me", headers=headers).json()["role"] == "MANAGER"
        assert anon_client.get("/api/v1/resources", headers=headers).status_code == 200
        assert anon_client.get(ROLES, headers=headers).status_code == 403

    def test_role_in_use_cannot_be_deleted(self, admin_client, regular_user):
        role = admin_client.post(ROLES, json={"name": "manager"}).json()
        admin_client.patch(f"/api/v1/users/{regular_user.id}", json={"role_id": role["id"]})
        response = admin_client.delete(f"{ROLES}/{role['id']}")
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "ROLE_IN_USE"
        assert response.json()["error"]["details"] == {"user_count": 1}

    def test_delete_unused_role(self, admin_client):
        role = admin_client.post(ROLES, json={"name": "temp"}).json()
        assert admin_client.delete(f"{ROLES}/{role['id']}").status_code == 204
        assert admin_client.get(f"{ROLES}/{role['id']}").status_code == 404
