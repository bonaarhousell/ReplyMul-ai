import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi import HTTPException

from backend.app.core.transaction import transaction
from backend.app.database.setup_db import get_db
from backend.app.main import app
from backend.app.models.communication_model import Channel, ChannelConnection
from backend.app.models.core_model import Tenant, User
from backend.app.services import channel_service, security


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Tenant.__table__.create(engine)
    User.__table__.create(engine)
    Channel.__table__.create(engine)
    ChannelConnection.__table__.create(engine)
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


def register(test_client, email):
    response = test_client.post("/api/v1/auth/register", json={
        "tenant": {
            "name_tenant": "Toko Satu",
            "business_type": "T-Shirts",
            "email": "toko@toko.com",
        },
        "owner": {"username": "owner", "email": email, "password": "rahasia123"},
    })
    assert response.status_code == 201
    return response.json()


def login_headers(test_client, email, password="rahasia123"):
    response = test_client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def connection_payload(**overrides):
    data = {
        "external_account_id": "ext-1",
        "phone_number_id": "phone-1",
        "access_token": "whatsapp-token-rahasia",
        "is_active": True,
    }
    data.update(overrides)
    return data


def test_create_connection_persists_encrypted_token_without_exposing_it(client):
    test_client, session_factory = client
    register(test_client, "owner@toko-a.com")
    headers = login_headers(test_client, "owner@toko-a.com")

    response = test_client.post(
        "/api/v1/channels/connections", json=connection_payload(), headers=headers
    )
    assert response.status_code == 201
    body = response.json()
    assert "access_token" not in body
    assert body["phone_number_id"] == "phone-1"
    assert body["is_active"] is True

    db = session_factory()
    try:
        stored = db.query(ChannelConnection).first()
        assert stored is not None
        assert stored.access_token != "whatsapp-token-rahasia"
        assert channel_service.get_decrypted_access_token(
            db, body["id_tenant"], body["id_channel_connection"]
        ) == "whatsapp-token-rahasia"
    finally:
        db.close()


def test_create_connection_requires_owner(client):
    test_client, session_factory = client
    register(test_client, "owner@toko-a.com")
    owner_headers = login_headers(test_client, "owner@toko-a.com")

    db = session_factory()
    db.add(User(
        id_tenant=1, username="staff", email="staff@toko-a.com",
        password_hash="hash", role="STAFF", is_active=True,
    ))
    db.commit()
    staff_id = db.query(User).filter(User.email == "staff@toko-a.com").first().id_user
    db.close()
    staff_headers = {"Authorization": f"Bearer {security.create_access_token(staff_id)}"}

    assert test_client.post(
        "/api/v1/channels/connections", json=connection_payload(), headers=staff_headers
    ).status_code == 403
    assert test_client.post(
        "/api/v1/channels/connections", json=connection_payload()
    ).status_code == 401
    assert test_client.post(
        "/api/v1/channels/connections", json=connection_payload(), headers=owner_headers
    ).status_code == 201


def test_conflicts_return_409_not_500(client, monkeypatch):
    test_client, session_factory = client
    register(test_client, "owner@toko-a.com")
    register(test_client, "owner@toko-b.com")
    headers_a = login_headers(test_client, "owner@toko-a.com")
    headers_b = login_headers(test_client, "owner@toko-b.com")

    assert test_client.post(
        "/api/v1/channels/connections", json=connection_payload(), headers=headers_a
    ).status_code == 201

    second_active = test_client.post(
        "/api/v1/channels/connections", json=connection_payload(), headers=headers_a
    )
    assert second_active.status_code == 409

    shared_external = test_client.post(
        "/api/v1/channels/connections", json=connection_payload(), headers=headers_b
    )
    assert shared_external.status_code == 409

    monkeypatch.setattr(channel_service, "_get_active_connection", lambda *args: None)
    raced_active = test_client.post(
        "/api/v1/channels/connections",
        json=connection_payload(external_account_id="ext-race"),
        headers=headers_a,
    )
    assert raced_active.status_code == 409

    db = session_factory()
    try:
        assert db.query(func.count(ChannelConnection.id_channel_connection)).scalar() == 1
    finally:
        db.close()


def test_transaction_translates_commit_time_integrity_error_to_409(client):
    _, session_factory = client
    first_db = session_factory()
    with transaction(first_db):
        channel = channel_service.get_or_create_whatsapp_channel(first_db)
        id_channel = channel.id_channel
        first_db.add(ChannelConnection(
            id_tenant=1, id_channel=id_channel,
            external_account_id="ext-1", phone_number_id="p1",
            access_token="t1", is_active=True,
        ))
    first_db.close()

    with pytest.raises(HTTPException) as exc_info:
        with session_factory() as second_db:
            with transaction(second_db):
                second_db.add(ChannelConnection(
                    id_tenant=1, id_channel=id_channel,
                    external_account_id="ext-2", phone_number_id="p2",
                    access_token="t2", is_active=True,
                ))

    assert exc_info.value.status_code == 409
    with session_factory() as check:
        assert check.query(func.count(ChannelConnection.id_channel_connection)).scalar() == 1


def test_get_and_list_connections_are_tenant_scoped_and_paginated(client):
    test_client, _ = client
    register(test_client, "owner@toko-a.com")
    register(test_client, "owner@toko-b.com")
    headers_a = login_headers(test_client, "owner@toko-a.com")
    headers_b = login_headers(test_client, "owner@toko-b.com")

    created = test_client.post(
        "/api/v1/channels/connections",
        json=connection_payload(external_account_id="ext-a"),
        headers=headers_a,
    )
    conn_id = created.json()["id_channel_connection"]
    assert test_client.post(
        "/api/v1/channels/connections",
        json=connection_payload(external_account_id="ext-b"),
        headers=headers_b,
    ).status_code == 201

    listed = test_client.get("/api/v1/channels/connections?limit=1&offset=0", headers=headers_a)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert [item["id_channel_connection"] for item in listed.json()["items"]] == [conn_id]

    fetched = test_client.get(f"/api/v1/channels/connections/{conn_id}", headers=headers_a)
    assert fetched.status_code == 200
    assert "access_token" not in fetched.json()
    assert test_client.get(
        f"/api/v1/channels/connections/{conn_id}", headers=headers_b
    ).status_code == 404


def test_update_connection_requires_owner_and_persists_changes(client):
    test_client, session_factory = client
    register(test_client, "owner@toko-a.com")
    headers = login_headers(test_client, "owner@toko-a.com")

    created = test_client.post(
        "/api/v1/channels/connections", json=connection_payload(), headers=headers
    )
    conn_id = created.json()["id_channel_connection"]

    db = session_factory()
    db.add(User(
        id_tenant=1, username="staff", email="staff@toko-a.com",
        password_hash="hash", role="STAFF", is_active=True,
    ))
    db.commit()
    staff_id = db.query(User).filter(User.email == "staff@toko-a.com").first().id_user
    db.close()
    staff_headers = {"Authorization": f"Bearer {security.create_access_token(staff_id)}"}

    assert test_client.patch(
        f"/api/v1/channels/connections/{conn_id}",
        json={"phone_number_id": "phone-baru"},
        headers=staff_headers,
    ).status_code == 403

    updated = test_client.patch(
        f"/api/v1/channels/connections/{conn_id}",
        json={"phone_number_id": "phone-baru", "access_token": "token-baru"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert "access_token" not in updated.json()
    assert updated.json()["phone_number_id"] == "phone-baru"

    db = session_factory()
    try:
        assert channel_service.get_decrypted_access_token(db, 1, conn_id) == "token-baru"
    finally:
        db.close()


def test_update_connection_other_tenant_returns_404(client):
    test_client, _ = client
    register(test_client, "owner@toko-a.com")
    register(test_client, "owner@toko-b.com")
    headers_a = login_headers(test_client, "owner@toko-a.com")
    headers_b = login_headers(test_client, "owner@toko-b.com")

    conn_id = test_client.post(
        "/api/v1/channels/connections",
        json=connection_payload(external_account_id="ext-a"),
        headers=headers_a,
    ).json()["id_channel_connection"]

    assert test_client.patch(
        f"/api/v1/channels/connections/{conn_id}",
        json={"phone_number_id": "phone-baru"},
        headers=headers_b,
    ).status_code == 404


def test_no_endpoint_accepts_id_tenant_from_body(client):
    test_client, session_factory = client
    register(test_client, "owner@toko-a.com")
    headers = login_headers(test_client, "owner@toko-a.com")

    assert test_client.post(
        "/api/v1/channels/connections",
        json={**connection_payload(), "id_tenant": 99},
        headers=headers,
    ).status_code == 422

    conn_id = test_client.post(
        "/api/v1/channels/connections", json=connection_payload(), headers=headers
    ).json()["id_channel_connection"]
    assert test_client.patch(
        f"/api/v1/channels/connections/{conn_id}",
        json={"phone_number_id": "phone-baru", "id_tenant": 99},
        headers=headers,
    ).status_code == 422

    db = session_factory()
    try:
        stored = db.query(ChannelConnection).filter(
            ChannelConnection.id_channel_connection == conn_id
        ).first()
        assert stored is not None
        assert stored.id_tenant == 1
    finally:
        db.close()
