from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database.setup_db import get_db
from backend.app.main import app
from backend.app.models.core_model import Tenant, User
from backend.app.services import security


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Tenant.__table__.create(engine)
    User.__table__.create(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app), session_factory
    app.dependency_overrides.clear()
    engine.dispose()


def register(client, email="owner@toko.com"):
    return client.post("/api/v1/auth/register", json={
        "tenant": {
            "name_tenant": "Toko Satu",
            "business_type": "T-Shirts",
            "email": "toko@toko.com",
        },
        "owner": {"username": "owner", "email": email, "password": "rahasia123"},
    })


def login_headers(client, email, password="rahasia123"):
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_register_returns_201_without_password_hash(client):
    test_client, session_factory = client
    response = register(test_client)

    assert response.status_code == 201
    body = response.json()
    assert body["tenant"]["name_tenant"] == "Toko Satu"
    assert body["user"]["role"] == "OWNER"
    assert body["user"]["id_tenant"] == body["tenant"]["id_tenant"]
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]

    db = session_factory()
    try:
        assert db.query(Tenant).filter(Tenant.id_tenant == body["tenant"]["id_tenant"]).first() is not None
        assert db.query(User).filter(User.id_user == body["user"]["id_user"]).first() is not None
    finally:
        db.close()


def test_login_issues_token_and_rejects_wrong_password(client):
    test_client, _ = client
    register(test_client)

    success = test_client.post(
        "/api/v1/auth/login", json={"email": "owner@toko.com", "password": "rahasia123"}
    )
    assert success.status_code == 200
    assert success.json()["token_type"] == "bearer"
    assert success.json()["access_token"]

    failure = test_client.post(
        "/api/v1/auth/login", json={"email": "owner@toko.com", "password": "salah"}
    )
    assert failure.status_code == 401


def test_protected_endpoints_require_authentication(client):
    test_client, _ = client

    assert test_client.get("/api/v1/tenants/me").status_code == 401
    assert test_client.get("/api/v1/users/me").status_code == 401
    assert test_client.get("/api/v1/users").status_code == 401


def test_tenant_me_get_and_patch_use_authenticated_tenant(client):
    test_client, session_factory = client
    register(test_client, "owner@toko-a.com")
    register(test_client, "owner@toko-b.com")
    headers = login_headers(test_client, "owner@toko-a.com")

    current = test_client.get("/api/v1/tenants/me", headers=headers)
    assert current.status_code == 200
    id_tenant = current.json()["id_tenant"]

    updated = test_client.patch(
        "/api/v1/tenants/me", json={"phone_number": "08123456"}, headers=headers
    )
    assert updated.status_code == 200
    assert updated.json()["id_tenant"] == id_tenant
    assert updated.json()["phone_number"] == "08123456"
    assert updated.json()["name_tenant"] == "Toko Satu"

    db = session_factory()
    try:
        assert db.query(Tenant).filter(Tenant.id_tenant == id_tenant).first().phone_number == "08123456"
    finally:
        db.close()


def test_user_me_get_and_patch_profile_rejects_role_change(client):
    test_client, session_factory = client
    register(test_client)
    headers = login_headers(test_client, "owner@toko.com")

    profile = test_client.get("/api/v1/users/me", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["role"] == "OWNER"

    updated = test_client.patch(
        "/api/v1/users/me", json={"username": "ownerbaru"}, headers=headers
    )
    assert updated.status_code == 200
    assert updated.json()["username"] == "ownerbaru"
    assert updated.json()["email"] == "owner@toko.com"

    db = session_factory()
    try:
        assert db.query(User).filter(User.email == "owner@toko.com").first().username == "ownerbaru"
    finally:
        db.close()

    forbidden = test_client.patch(
        "/api/v1/users/me", json={"role": "STAFF"}, headers=headers
    )
    assert forbidden.status_code == 422


def test_user_list_is_tenant_scoped_and_paginated(client):
    test_client, _ = client
    register(test_client, "owner@toko-a.com")
    register(test_client, "owner@toko-b.com")
    headers_a = login_headers(test_client, "owner@toko-a.com")

    response = test_client.get("/api/v1/users?limit=1&offset=0", headers=headers_a)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["limit"] == 1
    assert body["offset"] == 0
    assert len(body["items"]) == 1
    assert body["items"][0]["email"] == "owner@toko-a.com"


def test_user_get_by_id_returns_404_for_other_tenant(client):
    test_client, _ = client
    register(test_client, "owner@toko-a.com")
    register(test_client, "owner@toko-b.com")
    headers_a = login_headers(test_client, "owner@toko-a.com")
    id_user_b = test_client.get("/api/v1/users/me", headers=login_headers(test_client, "owner@toko-b.com")).json()["id_user"]

    assert test_client.get(f"/api/v1/users/{id_user_b}", headers=headers_a).status_code == 404


def test_user_role_change_requires_owner_and_tenant_scope(client):
    test_client, session_factory = client
    register(test_client, "owner@toko-a.com")
    register(test_client, "owner@toko-b.com")
    owner_a_headers = login_headers(test_client, "owner@toko-a.com")
    owner_b_id = test_client.get("/api/v1/users/me", headers=login_headers(test_client, "owner@toko-b.com")).json()["id_user"]

    db = session_factory()
    db.add(User(
        id_tenant=1,
        username="staff",
        email="staff@toko-a.com",
        password_hash="hash",
        role="STAFF",
        is_active=True,
    ))
    db.commit()
    staff_id = db.query(User).filter(User.email == "staff@toko-a.com").first().id_user
    db.close()
    staff_headers = {"Authorization": f"Bearer {security.create_access_token(staff_id)}"}

    assert test_client.patch(
        f"/api/v1/users/{staff_id}/role",
        json={"role": "OWNER"},
        headers=staff_headers,
    ).status_code == 403

    assert test_client.patch(
        f"/api/v1/users/{owner_b_id}/role",
        json={"role": "STAFF"},
        headers=owner_a_headers,
    ).status_code == 404

    success = test_client.patch(
        f"/api/v1/users/{staff_id}/role",
        json={"role": "OWNER"},
        headers=owner_a_headers,
    )
    assert success.status_code == 200
    assert success.json()["role"] == "OWNER"

    db = session_factory()
    try:
        assert db.query(User).filter(User.id_user == staff_id).first().role == "OWNER"
    finally:
        db.close()


def test_no_endpoint_accepts_id_tenant_from_request_body(client):
    test_client, _ = client
    register(test_client)
    headers = login_headers(test_client, "owner@toko.com")

    payload = {"tenant": {
        "name_tenant": "Toko Dua", "business_type": "Pants", "email": "toko2@toko.com", "id_tenant": 99
    }, "owner": {"username": "owner2", "email": "owner2@toko.com", "password": "rahasia123"}}
    assert test_client.post("/api/v1/auth/register", json=payload).status_code == 422
    assert test_client.patch(
        "/api/v1/tenants/me", json={"name_tenant": "Ubah", "id_tenant": 99}, headers=headers
    ).status_code == 422
    assert test_client.patch(
        "/api/v1/users/me", json={"username": "ubah", "id_tenant": 99}, headers=headers
    ).status_code == 422


def test_owner_cannot_change_own_role_via_router(client):
    test_client, session_factory = client
    register(test_client)
    headers = login_headers(test_client, "owner@toko.com")
    owner_id = test_client.get("/api/v1/users/me", headers=headers).json()["id_user"]

    response = test_client.patch(
        f"/api/v1/users/{owner_id}/role",
        json={"role": "STAFF"},
        headers=headers,
    )
    assert response.status_code == 409

    db = session_factory()
    assert db.query(User).filter(User.id_user == owner_id).first().role == "OWNER"
    db.close()


@pytest.mark.parametrize("query", [
    "limit=-1", "limit=0", "limit=101", "offset=-1",
])
def test_users_pagination_rejects_invalid_values(client, query):
    test_client, _ = client
    register(test_client)
    headers = login_headers(test_client, "owner@toko.com")

    assert test_client.get(f"/api/v1/users?{query}", headers=headers).status_code == 422


def test_users_pagination_accepts_max_limit(client):
    test_client, _ = client
    register(test_client)
    headers = login_headers(test_client, "owner@toko.com")

    response = test_client.get("/api/v1/users?limit=100&offset=0", headers=headers)
    assert response.status_code == 200
    assert response.json()["limit"] == 100


def test_password_hash_never_returned_by_register_login_or_user_endpoints(client):
    test_client, _ = client
    registered = register(test_client)
    logged_in = test_client.post(
        "/api/v1/auth/login", json={"email": "owner@toko.com", "password": "rahasia123"}
    )
    headers = {"Authorization": f"Bearer {logged_in.json()['access_token']}"}
    owner_id = registered.json()["user"]["id_user"]

    responses = [
        registered,
        logged_in,
        test_client.get("/api/v1/users/me", headers=headers),
        test_client.get("/api/v1/users", headers=headers),
        test_client.get(f"/api/v1/users/{owner_id}", headers=headers),
        test_client.patch("/api/v1/users/me", json={"username": "ubah"}, headers=headers),
    ]

    for response in responses:
        assert response.status_code in (200, 201)
        assert "password_hash" not in response.text
        assert "password" not in response.json().get("user", {})
