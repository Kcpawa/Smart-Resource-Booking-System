from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import RefreshToken
from app.utils.datetime_utils import utc_now
from tests.conftest import DEFAULT_PASSWORD, create_user

AUTH = "/api/v1/auth"


def error_code(response) -> str:
    return response.json()["error"]["code"]


def login(client, email="user@example.com"):
    response = client.post(f"{AUTH}/login", json={"email": email, "password": DEFAULT_PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()


def test_login_returns_one_day_access_and_seven_day_refresh(anon_client, regular_user):
    body = login(anon_client)
    assert body["expires_in"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    assert body["refresh_expires_in"] == settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600
    assert body["refresh_token"] and body["refresh_token"] != body["access_token"]


def test_defaults_are_one_day_and_seven_days():
    fields = type(settings).model_fields
    assert fields["ACCESS_TOKEN_EXPIRE_MINUTES"].default == 1440
    assert fields["REFRESH_TOKEN_EXPIRE_DAYS"].default == 7


def test_only_a_hash_is_stored(anon_client, db: Session, regular_user):
    body = login(anon_client)
    stored = db.scalars(select(RefreshToken)).all()
    assert len(stored) == 1
    assert stored[0].token_hash != body["refresh_token"] and len(stored[0].token_hash) == 64


def test_refresh_rotates_tokens(anon_client, regular_user):
    first = login(anon_client)
    response = anon_client.post(f"{AUTH}/refresh", json={"refresh_token": first["refresh_token"]})
    assert response.status_code == 200
    second = response.json()
    assert second["refresh_token"] != first["refresh_token"]
    assert second["user"]["email"] == "user@example.com"
    me = anon_client.get(f"{AUTH}/me", headers={"Authorization": f"Bearer {second['access_token']}"})
    assert me.status_code == 200

    reused = anon_client.post(f"{AUTH}/refresh", json={"refresh_token": first["refresh_token"]})
    assert reused.status_code == 401
    assert error_code(reused) == "INVALID_REFRESH_TOKEN"
    assert anon_client.post(f"{AUTH}/refresh", json={"refresh_token": second["refresh_token"]}).status_code == 200


def test_refresh_token_cannot_be_used_as_access_token(anon_client, regular_user):
    body = login(anon_client)
    response = anon_client.get(f"{AUTH}/me", headers={"Authorization": f"Bearer {body['refresh_token']}"})
    assert response.status_code == 401


def test_unknown_and_expired_refresh_tokens(anon_client, db: Session, regular_user):
    assert error_code(anon_client.post(f"{AUTH}/refresh", json={"refresh_token": "nope"})) == "INVALID_REFRESH_TOKEN"
    body = login(anon_client)
    db.execute(update(RefreshToken).values(expires_at=utc_now() - timedelta(seconds=1)))
    db.commit()
    response = anon_client.post(f"{AUTH}/refresh", json={"refresh_token": body["refresh_token"]})
    assert response.status_code == 401
    assert error_code(response) == "REFRESH_TOKEN_EXPIRED"


def test_logout_revokes_refresh_token(anon_client, regular_user):
    body = login(anon_client)
    assert anon_client.post(f"{AUTH}/logout", json={"refresh_token": body["refresh_token"]}).status_code == 204
    assert anon_client.post(f"{AUTH}/logout", json={"refresh_token": body["refresh_token"]}).status_code == 204
    assert anon_client.post(f"{AUTH}/refresh", json={"refresh_token": body["refresh_token"]}).status_code == 401


def test_disabled_user_cannot_refresh(anon_client, admin_client, regular_user):
    body = login(anon_client)
    admin_client.patch(f"/api/v1/users/{regular_user.id}", json={"is_active": False})
    response = anon_client.post(f"{AUTH}/refresh", json={"refresh_token": body["refresh_token"]})
    assert response.status_code == 401


def test_password_reset_revokes_sessions(anon_client, admin_client, regular_user):
    body = login(anon_client)
    admin_client.put(f"/api/v1/users/{regular_user.id}/password", json={"password": "NewPassword1"})
    response = anon_client.post(f"{AUTH}/refresh", json={"refresh_token": body["refresh_token"]})
    assert response.status_code == 401


def test_each_login_is_a_separate_session(anon_client, db: Session):
    create_user(db, "multi@example.com")
    a = login(anon_client, "multi@example.com")
    b = login(anon_client, "multi@example.com")
    anon_client.post(f"{AUTH}/logout", json={"refresh_token": a["refresh_token"]})
    assert anon_client.post(f"{AUTH}/refresh", json={"refresh_token": b["refresh_token"]}).status_code == 200
