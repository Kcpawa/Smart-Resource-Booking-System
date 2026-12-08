from collections.abc import Generator
from pathlib import Path

import psycopg
import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url

from app.core import config

_real_url = make_url(config.settings.DATABASE_URL)
TEST_URL = _real_url.set(database=f"{_real_url.database}_test")
config.settings.DATABASE_URL = TEST_URL.render_as_string(hide_password=False)
config.settings.BCRYPT_ROUNDS = 4

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import SessionLocal, engine  # noqa: E402
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User, UserRole  # noqa: E402
from app.repositories.role_repository import RoleRepository  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _recreate_test_database() -> None:
    with psycopg.connect(
        host=TEST_URL.host,
        port=TEST_URL.port or 5432,
        user=TEST_URL.username,
        password=TEST_URL.password,
        dbname="postgres",
        autocommit=True,
    ) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{TEST_URL.database}" WITH (FORCE)')
        conn.execute(f'CREATE DATABASE "{TEST_URL.database}"')


@pytest.fixture(scope="session", autouse=True)
def test_database() -> Generator[None, None, None]:
    _recreate_test_database()
    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables() -> Generator[None, None, None]:
    yield
    with engine.begin() as conn:
        conn.execute(
            text("TRUNCATE booking_history, bookings, resources, users RESTART IDENTITY CASCADE")
        )
        conn.execute(text("DELETE FROM roles WHERE name NOT IN ('ADMIN', 'USER')"))
        conn.execute(text("DELETE FROM resource_types WHERE id > 5"))


@pytest.fixture
def db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


DEFAULT_PASSWORD = "Password123"


def create_user(
    db: Session,
    email: str,
    role: UserRole = UserRole.USER,
    password: str = DEFAULT_PASSWORD,
    is_active: bool = True,
) -> User:
    user = User(
        full_name=email.split("@")[0].title(),
        email=email,
        password_hash=hash_password(password),
        role=RoleRepository(db).get_by_name(role),
        is_active=is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def auth_headers(user: User) -> dict[str, str]:
    token, _ = create_access_token(user.id, user.role_name)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_user(db: Session) -> User:
    return create_user(db, "admin@example.com", role=UserRole.ADMIN)


@pytest.fixture
def regular_user(db: Session) -> User:
    return create_user(db, "user@example.com")


@pytest.fixture
def anon_client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def admin_client(admin_user: User) -> Generator[TestClient, None, None]:
    with TestClient(app, headers=auth_headers(admin_user)) as test_client:
        yield test_client


@pytest.fixture
def user_client(regular_user: User) -> Generator[TestClient, None, None]:
    with TestClient(app, headers=auth_headers(regular_user)) as test_client:
        yield test_client
