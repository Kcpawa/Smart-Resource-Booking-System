import threading

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.models import UserRole
from tests.conftest import DEFAULT_PASSWORD, auth_headers, create_user

URL = "/api/v1/users"
ADMIN_ROLE_ID, USER_ROLE_ID = 1, 2

NEW_USER = {
    "full_name": "New Person",
    "email": "New.Person@Example.com",
    "password": "Welcome123",
    "role_id": USER_ROLE_ID,
}


def error_code(response) -> str:
    return response.json()["error"]["code"]


class TestPermissions:
    def test_regular_user_cannot_access(self, user_client):
        assert user_client.get(URL).status_code == 403
        assert user_client.post(URL, json=NEW_USER).status_code == 403

    def test_anonymous_cannot_access(self, anon_client):
        assert anon_client.get(URL).status_code == 401


class TestCreate:
    def test_admin_creates_user_with_role(self, admin_client, anon_client):
        response = admin_client.post(URL, json={**NEW_USER, "role_id": ADMIN_ROLE_ID})
        assert response.status_code == 201
        body = response.json()
        assert body["email"] == "new.person@example.com"
        assert body["role"] == "ADMIN" and body["role_id"] == ADMIN_ROLE_ID
        assert "password" not in body and "password_hash" not in body

        login = anon_client.post(
            "/api/v1/auth/login", json={"email": NEW_USER["email"], "password": NEW_USER["password"]}
        )
        assert login.status_code == 200
        assert login.json()["user"]["role"] == "ADMIN"

    def test_create_inactive_user(self, admin_client):
        body = admin_client.post(URL, json={**NEW_USER, "is_active": False}).json()
        assert body["is_active"] is False

    def test_unknown_role_rejected(self, admin_client):
        response = admin_client.post(URL, json={**NEW_USER, "role_id": 999})
        assert response.status_code == 422
        assert error_code(response) == "INVALID_ROLE"

    def test_duplicate_email_rejected(self, admin_client, regular_user):
        response = admin_client.post(URL, json={**NEW_USER, "email": "USER@example.com"})
        assert response.status_code == 409
        assert error_code(response) == "EMAIL_TAKEN"

    @pytest.mark.parametrize(
        ("field", "value"),
        [("password", "weak"), ("password", "noDigitsHere"), ("email", "bad"), ("full_name", "")],
    )
    def test_validation(self, admin_client, field, value):
        response = admin_client.post(URL, json={**NEW_USER, field: value})
        assert response.status_code == 422
        assert response.json()["error"]["details"][0]["field"] == field


class TestList:
    @pytest.fixture
    def people(self, db: Session, admin_user):
        create_user(db, "alice@example.com")
        create_user(db, "bob@example.com", is_active=False)
        create_user(db, "carol@example.com", role=UserRole.ADMIN)

    def test_list_and_filters(self, admin_client, people):
        emails = lambda params: [u["email"] for u in admin_client.get(URL, params=params).json()["items"]]
        assert admin_client.get(URL).json()["total"] == 4
        assert emails({"search": "ALI"}) == ["alice@example.com"]
        assert emails({"role_id": ADMIN_ROLE_ID, "sort_by": "email"}) == [
            "admin@example.com",
            "carol@example.com",
        ]
        assert emails({"is_active": False}) == ["bob@example.com"]

    def test_pagination(self, admin_client, people):
        body = admin_client.get(URL, params={"page_size": 3, "page": 2}).json()
        assert body["total"] == 4 and body["pages"] == 2 and len(body["items"]) == 1


class TestUpdate:
    def test_assign_role(self, admin_client, regular_user, anon_client):
        response = admin_client.patch(f"{URL}/{regular_user.id}", json={"role_id": ADMIN_ROLE_ID})
        assert response.status_code == 200
        assert response.json()["role"] == "ADMIN"
        me = anon_client.get("/api/v1/auth/me", headers=auth_headers(regular_user))
        assert me.json()["role"] == "ADMIN"

    def test_update_details(self, admin_client, regular_user):
        body = admin_client.patch(
            f"{URL}/{regular_user.id}", json={"full_name": "Renamed", "email": "renamed@example.com"}
        ).json()
        assert body["full_name"] == "Renamed" and body["email"] == "renamed@example.com"

    def test_disable_user_blocks_access(self, admin_client, regular_user, anon_client):
        admin_client.patch(f"{URL}/{regular_user.id}", json={"is_active": False})
        response = anon_client.get("/api/v1/auth/me", headers=auth_headers(regular_user))
        assert response.status_code == 403

    def test_email_conflict(self, admin_client, regular_user, admin_user):
        response = admin_client.patch(f"{URL}/{regular_user.id}", json={"email": "ADMIN@example.com"})
        assert response.status_code == 409

    def test_null_rejected(self, admin_client, regular_user):
        assert admin_client.patch(f"{URL}/{regular_user.id}", json={"role_id": None}).status_code == 422

    @pytest.mark.parametrize("change", [{"role_id": USER_ROLE_ID}, {"is_active": False}])
    def test_admin_cannot_demote_or_disable_self(self, admin_client, admin_user, change):
        response = admin_client.patch(f"{URL}/{admin_user.id}", json=change)
        assert response.status_code == 422
        assert error_code(response) == "SELF_MODIFICATION"

    def test_admin_can_edit_own_name(self, admin_client, admin_user):
        response = admin_client.patch(f"{URL}/{admin_user.id}", json={"full_name": "Boss"})
        assert response.status_code == 200

    def test_can_demote_another_admin(self, admin_client, db):
        other = create_user(db, "other-admin@example.com", role=UserRole.ADMIN)
        response = admin_client.patch(f"{URL}/{other.id}", json={"role_id": USER_ROLE_ID})
        assert response.status_code == 200

    def test_last_admin_protected_against_concurrent_demotion(self, db):
        a = create_user(db, "a@example.com", role=UserRole.ADMIN)
        b = create_user(db, "b@example.com", role=UserRole.ADMIN)
        barrier = threading.Barrier(2)
        results = []

        def demote(actor, target):
            with TestClient(app, headers=auth_headers(actor)) as c:
                barrier.wait()
                results.append(c.patch(f"{URL}/{target.id}", json={"role_id": USER_ROLE_ID}).status_code)

        threads = [
            threading.Thread(target=demote, args=(a, b)),
            threading.Thread(target=demote, args=(b, a)),
        ]
        [t.start() for t in threads]
        [t.join() for t in threads]

        assert sorted(results)[0] == 200 and results.count(200) == 1
        db.expire_all()
        admins = [u for u in (db.get(type(a), a.id), db.get(type(b), b.id)) if u.is_admin]
        assert len(admins) == 1


class TestPassword:
    def test_reset_password(self, admin_client, regular_user, anon_client):
        response = admin_client.put(f"{URL}/{regular_user.id}/password", json={"password": "Brand9New"})
        assert response.status_code == 200
        login = lambda pw: anon_client.post(
            "/api/v1/auth/login", json={"email": regular_user.email, "password": pw}
        ).status_code
        assert login(DEFAULT_PASSWORD) == 401
        assert login("Brand9New") == 200

    def test_weak_password_rejected(self, admin_client, regular_user):
        response = admin_client.put(f"{URL}/{regular_user.id}/password", json={"password": "short"})
        assert response.status_code == 422


class TestDelete:
    def test_delete_user(self, admin_client, regular_user):
        assert admin_client.delete(f"{URL}/{regular_user.id}").status_code == 204
        assert admin_client.get(f"{URL}/{regular_user.id}").status_code == 404

    def test_cannot_delete_self(self, admin_client, admin_user):
        response = admin_client.delete(f"{URL}/{admin_user.id}")
        assert response.status_code == 422
        assert error_code(response) == "SELF_MODIFICATION"

    def test_missing_user(self, admin_client):
        assert admin_client.delete(f"{URL}/9999").status_code == 404
