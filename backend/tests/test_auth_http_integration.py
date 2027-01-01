import time
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
import jwt
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core.config import get_settings
from backend.app.database.setup_db import get_db
from backend.app.models.core_model import Tenant, User
from backend.app.services import security


@pytest.fixture
def auth_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Tenant.__table__.create(engine)
    User.__table__.create(engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    db = TestingSessionLocal()
    db.add(Tenant(id_tenant=1, name_tenant="Toko Satu", business_type="T-Shirts"))
    db.add(User(
        id_user=1,
        id_tenant=1,
        username="owner",
        email="owner@toko.com",
        password_hash="hash",
        role="OWNER",
        is_active=True,
    ))
    db.add(User(
        id_user=2,
        id_tenant=1,
        username="staff",
        email="staff@toko.com",
        password_hash="hash",
        role="STAFF",
        is_active=True,
    ))
    db.commit()
    db.close()

    app = FastAPI()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    @app.get("/me")
    def me(user: User = Depends(security.get_current_user)):
        return {"id_user": user.id_user, "role": user.role, "is_active": user.is_active}

    @app.get("/owner-only")
    def owner_only(user: User = Depends(security.require_owner)):
        return {"id_user": user.id_user, "role": user.role}

    app.dependency_overrides[get_db] = override_get_db

    yield TestClient(app), TestingSessionLocal
    engine.dispose()


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def forge_token(payload: dict) -> str:
    settings = get_settings()
    return jwt.encode(payload, key=settings.secret_key, algorithm=settings.algorithm)


def test_me_without_token_returns_401(auth_client):
    client, _ = auth_client
    response = client.get("/me")

    assert response.status_code == 401
    assert "detail" in response.json()


def test_me_with_invalid_token_returns_401(auth_client):
    client, _ = auth_client
    response = client.get("/me", headers=auth_header("not-a-jwt"))

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid Token Error"


def test_me_with_expired_token_returns_401(auth_client):
    client, _ = auth_client
    token = forge_token({"id_user": 1, "exp": int(time.time()) - 10})
    response = client.get("/me", headers=auth_header(token))

    assert response.status_code == 401
    assert response.json()["detail"] == "Expired Token Error"


def test_me_with_valid_token_returns_user_without_password_hash(auth_client):
    client, _ = auth_client
    token = security.create_access_token(1)
    response = client.get("/me", headers=auth_header(token))

    assert response.status_code == 200
    assert response.json() == {"id_user": 1, "role": "OWNER", "is_active": True}
    assert "password_hash" not in response.json()


def test_me_with_unknown_user_token_returns_401(auth_client):
    client, _ = auth_client
    token = security.create_access_token(999)
    response = client.get("/me", headers=auth_header(token))

    assert response.status_code == 401
    assert response.json()["detail"] == "Access Denied"


def test_me_with_deactivated_user_token_returns_401(auth_client):
    client, session_factory = auth_client
    token = security.create_access_token(1)

    assert client.get("/me", headers=auth_header(token)).status_code == 200

    writer = session_factory()
    user = writer.query(User).filter(User.id_user == 1).first()
    user.is_active = False
    writer.commit()
    writer.close()

    response = client.get("/me", headers=auth_header(token))
    assert response.status_code == 401
    assert response.json()["detail"] == "Access Denied"


def test_owner_only_allows_owner(auth_client):
    client, _ = auth_client
    token = security.create_access_token(1)
    response = client.get("/owner-only", headers=auth_header(token))

    assert response.status_code == 200
    assert response.json() == {"id_user": 1, "role": "OWNER"}


def test_owner_only_forbids_staff(auth_client):
    client, _ = auth_client
    token = security.create_access_token(2)
    response = client.get("/owner-only", headers=auth_header(token))

    assert response.status_code == 403
    assert response.json()["detail"] == "Insufficient role"


def test_owner_only_without_token_returns_401(auth_client):
    client, _ = auth_client

    assert client.get("/owner-only").status_code == 401


def test_owner_only_rejects_deactivated_owner_with_401(auth_client):
    client, session_factory = auth_client
    token = security.create_access_token(1)

    writer = session_factory()
    user = writer.query(User).filter(User.id_user == 1).first()
    user.is_active = False
    writer.commit()
    writer.close()

    assert client.get("/owner-only", headers=auth_header(token)).status_code == 401
