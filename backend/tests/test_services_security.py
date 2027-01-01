import time
from fastapi import HTTPException
import jwt
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core.config import get_settings
from backend.app.models.core_model import Tenant, User
from backend.app.services import encryption, security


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
    session.add(Tenant(id_tenant=1, name_tenant="Toko Satu", business_type="T-Shirts"))
    session.add(User(
        id_user=1,
        id_tenant=1,
        username="owner",
        email="owner@toko.com",
        password_hash="hash",
        role="OWNER",
        is_active=True,
    ))
    session.add(User(
        id_user=2,
        id_tenant=1,
        username="staff",
        email="staff@toko.com",
        password_hash="hash",
        role="STAFF",
        is_active=True,
    ))
    session.commit()

    yield session, session_factory
    session.close()
    engine.dispose()


def forge_token(payload: dict) -> str:
    settings = get_settings()
    return jwt.encode(payload, key=settings.secret_key, algorithm=settings.algorithm)


def assert_http_error(status_code: int, fn):
    with pytest.raises(HTTPException) as exc_info:
        fn()
    assert exc_info.value.status_code == status_code


def test_encrypt_decrypt_round_trip():
    plaintext = "whatsapp-access-token-sample"
    ciphertext = encryption.encrypt_token(plaintext)

    assert ciphertext != plaintext
    assert encryption.decrypt_token(ciphertext) == plaintext
    assert encryption.encrypt_token(plaintext) != ciphertext


def test_create_access_token_uses_unix_exp_timestamp():
    settings = get_settings()
    token = security.create_access_token(1)
    payload = jwt.decode(
        token,
        key=settings.secret_key,
        algorithms=[settings.algorithm],
        options={"verify_exp": False},
    )

    assert isinstance(payload["exp"], int)
    assert payload["id_user"] == 1
    assert payload["exp"] > int(time.time())


def test_expired_token_is_rejected(db_session):
    session, _ = db_session
    token = forge_token({"id_user": 1, "exp": int(time.time()) - 10})

    assert_http_error(401, lambda: security.get_current_user(token=token, db=session))


def test_token_without_exp_is_rejected(db_session):
    session, _ = db_session
    token = forge_token({"id_user": 1})

    assert_http_error(401, lambda: security.get_current_user(token=token, db=session))


def test_token_without_id_user_is_rejected(db_session):
    session, _ = db_session
    token = forge_token({"exp": int(time.time()) + 600})

    assert_http_error(401, lambda: security.get_current_user(token=token, db=session))


def test_invalid_token_is_rejected(db_session):
    session, _ = db_session

    assert_http_error(
        401, lambda: security.get_current_user(token="not-a-jwt", db=session)
    )


def test_unknown_user_returns_401(db_session):
    session, _ = db_session
    token = security.create_access_token(999)

    assert_http_error(401, lambda: security.get_current_user(token=token, db=session))


def test_inactive_user_returns_401_and_revokes_existing_token(db_session):
    session, session_factory = db_session
    token = security.create_access_token(2)

    assert security.get_current_user(token=token, db=session).id_user == 2

    writer = session_factory()
    user = writer.query(User).filter(User.id_user == 2).first()
    user.is_active = False
    writer.commit()
    writer.close()
    session.expire_all()

    assert_http_error(401, lambda: security.get_current_user(token=token, db=session))


def test_owner_passes_owner_authorization(db_session):
    session, _ = db_session
    token = security.create_access_token(1)
    user = security.get_current_user(token=token, db=session)

    assert security.require_owner(current_user=user).id_user == 1


def test_staff_is_forbidden_from_owner_operation(db_session):
    session, _ = db_session
    token = security.create_access_token(2)
    user = security.get_current_user(token=token, db=session)

    assert_http_error(403, lambda: security.require_owner(current_user=user))
