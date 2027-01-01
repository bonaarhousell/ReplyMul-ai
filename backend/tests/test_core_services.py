import importlib
import pkgutil
import time
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
import jwt
import pytest
from pydantic import BaseModel
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import backend.app.schemas as schemas
from backend.app.core.config import get_settings
from backend.app.core.transaction import transaction
from backend.app.database.setup_db import get_db
from backend.app.models.core_model import Tenant, User
from backend.app.schemas.schemas_auth import LoginRequest, RegisterRequest
from backend.app.schemas.schemas_tenant import TenantCreate, TenantUpdate
from backend.app.schemas.schemas_user import (
    UserCreate,
    UserProfileUpdate,
    UserRoleUpdate,
)
from backend.app.services import auth_service, security, tenant_service, user_service


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Tenant.__table__.create(engine)
    User.__table__.create(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = session_factory()
    yield session, session_factory
    session.close()
    engine.dispose()


def register_payload(email: str = "owner@toko.com") -> RegisterRequest:
    return RegisterRequest(
        tenant={
            "name_tenant": "Toko Satu",
            "business_type": "T-Shirts",
            "email": "toko@toko.com",
        },
        owner={"username": "owner", "email": email, "password": "rahasia123"},
    )


def test_password_hash_and_verify_round_trip():
    hashed = user_service.hash_password("rahasia123")

    assert hashed.startswith(
        f"scrypt$n={user_service.SCRYPT_N},r={user_service.SCRYPT_R},"
        f"p={user_service.SCRYPT_P},dklen={user_service.SCRYPT_DKLEN}$"
    )
    assert user_service.verify_password("rahasia123", hashed)
    assert not user_service.verify_password("salah123", hashed)
    assert user_service.hash_password("rahasia123") != hashed


def test_verify_uses_parameters_stored_in_hash(monkeypatch):
    hashed = user_service.hash_password("rahasia123")
    monkeypatch.setattr(user_service, "SCRYPT_N", 2**15)
    monkeypatch.setattr(user_service, "SCRYPT_DKLEN", 64)

    assert user_service.verify_password("rahasia123", hashed)


def test_verify_password_rejects_invalid_hashes():
    assert not user_service.verify_password("rahasia123", None)
    assert not user_service.verify_password("rahasia123", "tidak-valid")
    assert not user_service.verify_password("rahasia123", "scrypt$zz$zz")
    assert not user_service.verify_password(
        "rahasia123", "scrypt$n=16384,r=8,p=1,dklen=32$zz$zz"
    )
    assert not user_service.verify_password(
        "rahasia123", "scrypt$n=3,r=8,p=1,dklen=32$00" * 2
    )


@pytest.mark.parametrize("params", [
    f"n={user_service.SCRYPT_MAX_N * 2},r=8,p=1,dklen=32",
    "n=16384,r=17,p=1,dklen=32",
    "n=16384,r=8,p=9,dklen=32",
    "n=16384,r=8,p=1,dklen=129",
    "n=16384,r=8,p=1,dklen=0",
])
def test_verify_rejects_scrypt_parameters_exceeding_bounds(params):
    assert not user_service.verify_password(
        "rahasia123", f"scrypt${params}${'00' * 16}${'00' * 32}"
    )


def test_transaction_commits_and_rolls_back(db_session):
    session, session_factory = db_session
    with transaction(session):
        tenant_service.create_tenant(
            session,
            TenantCreate(
                name_tenant="Toko Komit",
                business_type="T-Shirts",
                email="toko@komit.com",
            ),
        )
    check = session_factory()
    assert check.query(func.count(Tenant.id_tenant)).scalar() == 1
    check.close()

    with pytest.raises(RuntimeError):
        with transaction(session):
            tenant_service.create_tenant(
                session,
                TenantCreate(
                    name_tenant="Toko Gagal",
                    business_type="Pants",
                    email="toko@gagal.com",
                ),
            )
            raise RuntimeError("commit gagal")
    check = session_factory()
    assert check.query(func.count(Tenant.id_tenant)).scalar() == 1
    check.close()


def test_register_creates_tenant_and_owner_in_one_transaction(db_session):
    session, _ = db_session
    tenant, owner = register(session, register_payload())

    assert tenant.id_tenant == owner.id_tenant
    assert owner.role == "OWNER"
    assert owner.is_active is True
    assert owner.password_hash != "rahasia123"
    assert user_service.verify_password("rahasia123", owner.password_hash)
    assert session.query(func.count(Tenant.id_tenant)).scalar() == 1
    assert session.query(func.count(User.id_user)).scalar() == 1


def test_register_rolls_back_tenant_when_owner_email_duplicate(db_session):
    session, _ = db_session
    register(session, register_payload("owner@toko.com"))

    with pytest.raises(HTTPException) as exc_info:
        register(session, register_payload("owner@toko.com"))

    assert exc_info.value.status_code == 409
    assert session.query(func.count(Tenant.id_tenant)).scalar() == 1
    assert session.query(func.count(User.id_user)).scalar() == 1


def test_register_rolls_back_when_flush_fails(db_session, monkeypatch):
    session, session_factory = db_session
    original_flush = session.flush
    original_rollback = session.rollback
    flush_calls = 0
    rollbacks = []

    def failing_flush():
        nonlocal flush_calls
        flush_calls += 1
        if flush_calls == 2:
            raise RuntimeError("flush failed")
        return original_flush()

    def spy_rollback():
        rollbacks.append(True)
        return original_rollback()

    monkeypatch.setattr(session, "flush", failing_flush)
    monkeypatch.setattr(session, "rollback", spy_rollback)

    with pytest.raises(RuntimeError):
        register(session, register_payload())

    assert rollbacks == [True]
    check = session_factory()
    assert check.query(func.count(Tenant.id_tenant)).scalar() == 0
    assert check.query(func.count(User.id_user)).scalar() == 0
    check.close()


def test_register_rolls_back_when_commit_fails(db_session, monkeypatch):
    session, session_factory = db_session
    original_rollback = session.rollback
    rollbacks = []

    def failing_commit():
        raise RuntimeError("commit failed")

    def spy_rollback():
        rollbacks.append(True)
        return original_rollback()

    monkeypatch.setattr(session, "commit", failing_commit)
    monkeypatch.setattr(session, "rollback", spy_rollback)

    with pytest.raises(RuntimeError):
        register(session, register_payload())

    assert rollbacks == [True]
    check = session_factory()
    assert check.query(func.count(Tenant.id_tenant)).scalar() == 0
    assert check.query(func.count(User.id_user)).scalar() == 0
    check.close()


def test_password_hash_absent_from_response_schemas_logs_and_errors(db_session):
    from pathlib import Path

    for path in Path("backend/app").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "logging" not in source
        assert "print(" not in source

    for module_info in pkgutil.iter_modules(schemas.__path__):
        mod = importlib.import_module("backend.app.schemas." + module_info.name)
        for obj in vars(mod).values():
            if (
                isinstance(obj, type)
                and issubclass(obj, BaseModel)
                and obj.__module__ == mod.__name__
                and obj.__name__.endswith("Response")
            ):
                assert not any(
                    "password" in field or "hash" in field
                    for field in obj.model_fields
                )

    session, _ = db_session
    _, owner = register(session, register_payload())
    stored_hash = owner.password_hash

    with pytest.raises(HTTPException) as login_error:
        auth_service.login(
            session, LoginRequest(email=owner.email, password="salah123")
        )
    assert stored_hash not in login_error.value.detail

    with pytest.raises(HTTPException) as register_error:
        register(session, register_payload(owner.email))
    assert stored_hash not in register_error.value.detail


def test_login_returns_token_with_exp_and_id_user(db_session):
    session, _ = db_session
    tenant, owner = register(session, register_payload())
    settings = get_settings()

    token = auth_service.login(
        session, LoginRequest(email=owner.email, password="rahasia123")
    )
    payload = jwt.decode(
        token,
        key=settings.secret_key,
        algorithms=[settings.algorithm],
        options={"verify_exp": False},
    )

    assert payload["id_user"] == owner.id_user
    assert isinstance(payload["exp"], int)
    assert payload["exp"] > int(time.time())


@pytest.mark.parametrize("email,password", [
    ("owner@toko.com", "salah123"),
    ("tidakada@toko.com", "rahasia123"),
])
def test_login_rejects_invalid_credentials(db_session, email, password):
    session, _ = db_session
    register(session, register_payload())

    with pytest.raises(HTTPException) as exc_info:
        auth_service.login(session, LoginRequest(email=email, password=password))

    assert exc_info.value.status_code == 401


def test_login_rejects_inactive_user(db_session):
    session, _ = db_session
    _, owner = register(session, register_payload())
    owner.is_active = False
    session.commit()

    with pytest.raises(HTTPException) as exc_info:
        auth_service.login(
            session, LoginRequest(email=owner.email, password="rahasia123")
        )

    assert exc_info.value.status_code == 401


def test_tenant_get_and_update_with_exclude_unset(db_session):
    session, _ = db_session
    tenant, _ = register(session, register_payload())

    updated = tenant_service.update_tenant(session, tenant.id_tenant, TenantUpdate(phone_number="08123456"))

    assert updated.name_tenant == "Toko Satu"
    assert updated.phone_number == "08123456"
    assert tenant_service.get_tenant(session, tenant.id_tenant).id_tenant == tenant.id_tenant


def test_tenant_update_missing_returns_404(db_session):
    session, _ = db_session

    with pytest.raises(HTTPException) as exc_info:
        tenant_service.update_tenant(session, 999, TenantUpdate(phone_number="08123456"))

    assert exc_info.value.status_code == 404


def test_user_create_defaults_to_staff_and_rejects_duplicate_email(db_session):
    session, _ = db_session
    tenant, owner = register(session, register_payload())
    payload = UserCreate(username="staff", email="staff@toko.com", password="rahasia123")

    staff = user_service.create_user(session, tenant.id_tenant, payload)
    assert staff.role == "STAFF"
    assert staff.id_tenant == owner.id_tenant

    with pytest.raises(HTTPException) as exc_info:
        user_service.create_user(session, tenant.id_tenant, payload)
    assert exc_info.value.status_code == 409


def test_user_queries_are_scoped_to_tenant(db_session):
    session, _ = db_session
    tenant_a, owner_a = register(session, register_payload("owner@toko-a.com"))
    tenant_b, owner_b = register(session, register_payload("owner@toko-b.com"))

    assert user_service.get_user(session, owner_b.id_user, tenant_a.id_tenant) is None
    assert [u.id_user for u in user_service.list_users(session, tenant_a.id_tenant)] == [owner_a.id_user]
    assert [u.id_user for u in user_service.list_users(session, tenant_b.id_tenant)] == [owner_b.id_user]


def test_user_profile_update_is_scoped_and_preserves_unset_fields(db_session):
    session, _ = db_session
    tenant_a, owner_a = register(session, register_payload("owner@toko-a.com"))
    _, owner_b = register(session, register_payload("owner@toko-b.com"))

    with pytest.raises(HTTPException) as exc_info:
        user_service.update_user_profile(
            session, owner_b.id_user, tenant_a.id_tenant, UserProfileUpdate(username="hack")
        )
    assert exc_info.value.status_code == 404

    updated = user_service.update_user_profile(
        session, owner_a.id_user, tenant_a.id_tenant, UserProfileUpdate(username="ownerbaru")
    )
    assert updated.username == "ownerbaru"
    assert updated.email == owner_a.email
    assert updated.role == "OWNER"


def test_user_profile_update_rejects_duplicate_email(db_session):
    session, _ = db_session
    tenant, owner = register(session, register_payload())
    user_service.create_user(
        session,
        tenant.id_tenant,
        UserCreate(username="staff", email="staff@toko.com", password="rahasia123"),
    )

    with pytest.raises(HTTPException) as exc_info:
        user_service.update_user_profile(
            session, owner.id_user, tenant.id_tenant, UserProfileUpdate(email="staff@toko.com")
        )
    assert exc_info.value.status_code == 409


def test_user_role_update_is_separate_and_scoped(db_session):
    session, _ = db_session
    tenant_a, owner_a = register(session, register_payload("owner@toko-a.com"))
    staff = user_service.create_user(
        session,
        tenant_a.id_tenant,
        UserCreate(username="staff", email="staff@toko.com", password="rahasia123"),
    )
    _, owner_b = register(session, register_payload("owner@toko-b.com"))

    with pytest.raises(HTTPException) as exc_info:
        user_service.update_user_role(
            session, owner_b.id_user, tenant_a.id_tenant, UserRoleUpdate(role="STAFF")
        )
    assert exc_info.value.status_code == 404

    updated = user_service.update_user_role(
        session, staff.id_user, tenant_a.id_tenant, UserRoleUpdate(role="OWNER")
    )
    assert updated.role == "OWNER"
    assert owner_a.role == "OWNER"


@pytest.fixture
def role_change_client(db_session):
    session, session_factory = db_session
    tenant_a, owner_a = register(
        session, register_payload("owner@toko-a.com")
    )
    staff_a = user_service.create_user(
        session,
        tenant_a.id_tenant,
        UserCreate(username="staff", email="staff@toko-a.com", password="rahasia123"),
    )
    _, owner_b = register(session, register_payload("owner@toko-b.com"))
    staff_b = user_service.create_user(
        session,
        owner_b.id_tenant,
        UserCreate(username="staff", email="staff@toko-b.com", password="rahasia123"),
    )
    session.commit()

    app = FastAPI()

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    @app.patch("/users/{id_user}/role")
    def change_role(
        id_user: int,
        payload: UserRoleUpdate,
        current_user: User = Depends(security.require_owner),
        db=Depends(get_db),
    ):
        updated = user_service.update_user_role(
            db,
            id_user,
            current_user.id_tenant,
            payload,
            actor_id_user=current_user.id_user,
        )
        return {"id_user": updated.id_user, "role": updated.role}

    app.dependency_overrides[get_db] = override_get_db

    def headers_for(id_user: int) -> dict[str, str]:
        return {"Authorization": f"Bearer {security.create_access_token(id_user)}"}

    yield TestClient(app), session_factory, {
        "owner_a": owner_a.id_user,
        "staff_a": staff_a.id_user,
        "owner_b": owner_b.id_user,
        "staff_b": staff_b.id_user,
        "headers_for": headers_for,
    }


def test_staff_cannot_change_own_role(role_change_client):
    client, session_factory, ctx = role_change_client

    response = client.patch(
        f"/users/{ctx['staff_a']}/role",
        json={"role": "OWNER"},
        headers=ctx["headers_for"](ctx["staff_a"]),
    )

    assert response.status_code == 403
    check = session_factory()
    assert check.query(User).filter(User.id_user == ctx["staff_a"]).first().role == "STAFF"
    check.close()


def test_staff_cannot_change_other_tenant_role(role_change_client):
    client, _, ctx = role_change_client

    response = client.patch(
        f"/users/{ctx['staff_b']}/role",
        json={"role": "OWNER"},
        headers=ctx["headers_for"](ctx["staff_a"]),
    )

    assert response.status_code == 403


def test_owner_cannot_change_other_tenant_user_role(role_change_client):
    client, session_factory, ctx = role_change_client

    response = client.patch(
        f"/users/{ctx['staff_b']}/role",
        json={"role": "OWNER"},
        headers=ctx["headers_for"](ctx["owner_a"]),
    )

    assert response.status_code == 404
    check = session_factory()
    assert check.query(User).filter(User.id_user == ctx["staff_b"]).first().role == "STAFF"
    check.close()


def test_owner_cannot_demote_self(role_change_client):
    client, session_factory, ctx = role_change_client

    response = client.patch(
        f"/users/{ctx['owner_a']}/role",
        json={"role": "STAFF"},
        headers=ctx["headers_for"](ctx["owner_a"]),
    )

    assert response.status_code == 409
    check = session_factory()
    assert check.query(User).filter(User.id_user == ctx["owner_a"]).first().role == "OWNER"
    check.close()


def test_owner_can_change_own_tenant_staff_role(role_change_client):
    client, _, ctx = role_change_client

    response = client.patch(
        f"/users/{ctx['staff_a']}/role",
        json={"role": "OWNER"},
        headers=ctx["headers_for"](ctx["owner_a"]),
    )

    assert response.status_code == 200
    assert response.json() == {"id_user": ctx["staff_a"], "role": "OWNER"}


def register(session, payload):
    with transaction(session):
        return auth_service.register(session, payload)
