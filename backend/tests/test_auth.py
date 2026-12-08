from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import User
from tests.conftest import DEFAULT_PASSWORD, auth_headers, create_user

AUTH = "/api/v1/auth"
RESOURCES = "/api/v1/resources"

VALID_REGISTRATION = {"full_name": "Jane Doe", "email": "Jane@Example.com", "password": "Secret123"}


def error_code(response) -> str:
    return response.json()["error"]["code"]


class TestRegister:
    def test_register_creates_regular_user(self, anon_client, db: Session):
        response = anon_client.post(f"{AUTH}/register", json=VALID_REGISTRATION)
        assert response.status_code == 201
        body = response.json()
        assert body["email"] == "jane@example.com"
        assert body["role"] == "USER"
        assert body["is_active"] is True
        assert "password" not in body and "password_hash" not in body

        stored = db.get(User, body["id"])
        assert stored.password_hash.startswith("$2")
        assert "Secret123" not in stored.password_hash

    def test_duplicate_email_is_case_insensitive(self, anon_client):
        anon_client.post(f"{AUTH}/register", json=VALID_REGISTRATION)
        response = anon_client.post(
            f"{AUTH}/register", json={**VALID_REGISTRATION, "email": "JANE@example.COM"}
        )
        assert response.status_code == 409
        assert error_code(response) == "EMAIL_TAKEN"

    @pytest.mark.parametrize(
        ("field", "value"),
        [
            ("password", "short1"),
            ("password", "onlyletters"),
            ("password", "12345678"),
            ("password", "a1" + "x" * 71),
            ("email", "not-an-email"),
            ("full_name", "J"),
        ],
    )
    def test_rejects_invalid_input(self, anon_client, field, value):
        response = anon_client.post(f"{AUTH}/register", json={**VALID_REGISTRATION, field: value})
        assert response.status_code == 422
        assert response.json()["error"]["details"][0]["field"] == field

    def test_cannot_self_register_as_admin(self, anon_client):
        response = anon_client.post(f"{AUTH}/register", json={**VALID_REGISTRATION, "role": "ADMIN"})
        assert response.status_code == 422


class TestLogin:
    def test_login_returns_working_token(self, anon_client, db):
        create_user(db, "bob@example.com")
        response = anon_client.post(
            f"{AUTH}/login", json={"email": "BOB@example.com", "password": DEFAULT_PASSWORD}
        )
        assert response.status_code == 200
        body = response.json()
        assert body["token_type"] == "bearer"
        assert body["expires_in"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        assert body["user"]["email"] == "bob@example.com"

        me = anon_client.get(
            f"{AUTH}/me", headers={"Authorization": f"Bearer {body['access_token']}"}
        )
        assert me.status_code == 200
        assert me.json()["email"] == "bob@example.com"

    def test_wrong_password_and_unknown_email_look_identical(self, anon_client, db):
        create_user(db, "bob@example.com")
        wrong_password = anon_client.post(
            f"{AUTH}/login", json={"email": "bob@example.com", "password": "WrongPass1"}
        )
        unknown_email = anon_client.post(
            f"{AUTH}/login", json={"email": "nobody@example.com", "password": "WrongPass1"}
        )
        assert wrong_password.status_code == unknown_email.status_code == 401
        assert wrong_password.json() == unknown_email.json()
        assert error_code(wrong_password) == "INVALID_CREDENTIALS"

    def test_disabled_account_cannot_log_in(self, anon_client, db):
        create_user(db, "gone@example.com", is_active=False)
        response = anon_client.post(
            f"{AUTH}/login", json={"email": "gone@example.com", "password": DEFAULT_PASSWORD}
        )
        assert response.status_code == 403
        assert error_code(response) == "ACCOUNT_DISABLED"


def _token(
    sub: str, *, secret: str | None = None, expires_delta=timedelta(hours=1), token_type: str | None = "access"
) -> str:
    now = datetime.now(timezone.utc)
    claims = {"sub": sub, "iat": now, "exp": now + expires_delta}
    if token_type is not None:
        claims["type"] = token_type
    return jwt.encode(
        claims,
        secret or settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


class TestTokens:
    def test_missing_token(self, anon_client):
        response = anon_client.get(f"{AUTH}/me")
        assert response.status_code == 401
        assert error_code(response) == "UNAUTHORIZED"
        assert response.headers["www-authenticate"] == "Bearer"

    @pytest.mark.parametrize(
        "make_token",
        [
            lambda uid: "garbage",
            lambda uid: _token(str(uid), expires_delta=timedelta(seconds=-1)),
            lambda uid: _token(str(uid), secret="another-secret-key-that-is-long-enough!!"),
            lambda uid: _token("999999"),
            lambda uid: _token("not-a-number"),
            lambda uid: _token(str(uid), token_type=None),
            lambda uid: _token(str(uid), token_type="refresh"),
        ],
        ids=["garbage", "expired", "wrong-signature", "unknown-user", "bad-subject", "no-type", "wrong-type"],
    )
    def test_invalid_tokens_are_rejected(self, anon_client, regular_user, make_token):
        response = anon_client.get(
            f"{AUTH}/me", headers={"Authorization": f"Bearer {make_token(regular_user.id)}"}
        )
        assert response.status_code == 401

    def test_token_of_disabled_user_stops_working(self, anon_client, db, regular_user):
        headers = auth_headers(regular_user)
        assert anon_client.get(f"{AUTH}/me", headers=headers).status_code == 200
        regular_user.is_active = False
        db.commit()
        response = anon_client.get(f"{AUTH}/me", headers=headers)
        assert response.status_code == 403
        assert error_code(response) == "ACCOUNT_DISABLED"


NEW_RESOURCE = {"name": "Room X", "type_id": 1, "location": "F1", "capacity": 4}


class TestResourcePermissions:
    def test_anonymous_cannot_list_resources(self, anon_client):
        assert anon_client.get(RESOURCES).status_code == 401

    def test_user_can_view_resources(self, user_client, admin_client):
        created = admin_client.post(RESOURCES, json=NEW_RESOURCE).json()
        assert user_client.get(RESOURCES).json()["total"] == 1
        assert user_client.get(f"{RESOURCES}/{created['id']}").status_code == 200

    def test_user_cannot_modify_resources(self, user_client, admin_client):
        created = admin_client.post(RESOURCES, json=NEW_RESOURCE).json()
        rid = created["id"]
        attempts = [
            user_client.post(RESOURCES, json={**NEW_RESOURCE, "name": "Room Y"}),
            user_client.patch(f"{RESOURCES}/{rid}", json={"capacity": 10}),
            user_client.patch(f"{RESOURCES}/{rid}/status", json={"status": "INACTIVE"}),
            user_client.delete(f"{RESOURCES}/{rid}"),
        ]
        for response in attempts:
            assert response.status_code == 403
            assert error_code(response) == "FORBIDDEN"
        assert admin_client.get(f"{RESOURCES}/{rid}").json() == created

    def test_health_is_public(self, anon_client):
        assert anon_client.get("/api/v1/health").status_code == 200
