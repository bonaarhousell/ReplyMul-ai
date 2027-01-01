import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core.transaction import transaction
from backend.app.models.communication_model import Channel, ChannelConnection
from backend.app.schemas.schemas_channel import (
    ChannelConnectionCreate,
    ChannelConnectionResponse,
    ChannelConnectionUpdate,
)
from backend.app.services import channel_service


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Channel.__table__.create(engine)
    ChannelConnection.__table__.create(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = session_factory()
    yield session, session_factory
    session.close()
    engine.dispose()


def create_payload(**overrides):
    data = {
        "external_account_id": "ext-1",
        "phone_number_id": "phone-1",
        "access_token": "whatsapp-token-rahasia",
        "is_active": True,
    }
    data.update(overrides)
    return ChannelConnectionCreate(**data)


def test_get_or_create_whatsapp_channel_is_idempotent(db_session):
    session, _ = db_session
    with transaction(session):
        first = channel_service.get_or_create_whatsapp_channel(session)
        second = channel_service.get_or_create_whatsapp_channel(session)
    assert first.id_channel == second.id_channel
    assert session.query(func.count(Channel.id_channel)).scalar() == 1


def test_create_connection_encrypts_token_and_decrypts_internally(db_session):
    session, _ = db_session
    with transaction(session):
        connection = channel_service.create_connection(session, 1, create_payload())

    assert connection.id_tenant == 1
    assert connection.access_token != "whatsapp-token-rahasia"
    assert channel_service.get_decrypted_access_token(
        session, 1, connection.id_channel_connection
    ) == "whatsapp-token-rahasia"
    assert session.query(func.count(Channel.id_channel)).scalar() == 1


def test_create_connection_allows_one_active_per_tenant(db_session):
    session, _ = db_session
    with transaction(session):
        channel_service.create_connection(session, 1, create_payload())

        with pytest.raises(HTTPException) as exc_info:
            channel_service.create_connection(session, 1, create_payload())
        assert exc_info.value.status_code == 409

        inactive = channel_service.create_connection(
            session, 1, create_payload(external_account_id="ext-inactive", is_active=False)
        )
        assert inactive.is_active is False

        other_tenant = channel_service.create_connection(
            session, 2, create_payload(external_account_id="ext-2")
        )
        assert other_tenant.id_tenant == 2


def test_connections_are_tenant_scoped(db_session):
    session, _ = db_session
    with transaction(session):
        conn_a = channel_service.create_connection(session, 1, create_payload(external_account_id="ext-1"))
        channel_service.create_connection(session, 2, create_payload(external_account_id="ext-2"))

    assert channel_service.get_connection(session, 2, conn_a.id_channel_connection) is None
    assert [c.id_tenant for c in channel_service.list_connections(session, 1)] == [1]
    assert channel_service.count_connections(session, 1) == 1
    assert channel_service.count_connections(session, 2) == 1

    with pytest.raises(HTTPException) as exc_info:
        channel_service.get_decrypted_access_token(session, 2, conn_a.id_channel_connection)
    assert exc_info.value.status_code == 404


def test_update_connection_encrypts_token_only_when_provided(db_session):
    session, _ = db_session
    with transaction(session):
        connection = channel_service.create_connection(session, 1, create_payload())
        original_ciphertext = connection.access_token

        updated = channel_service.update_connection(
            session,
            1,
            connection.id_channel_connection,
            ChannelConnectionUpdate(phone_number_id="phone-2"),
        )
    assert updated.access_token == original_ciphertext
    assert updated.phone_number_id == "phone-2"

    with transaction(session):
        channel_service.update_connection(
            session,
            1,
            connection.id_channel_connection,
            ChannelConnectionUpdate(access_token="token-baru"),
        )
    assert channel_service.get_decrypted_access_token(
        session, 1, connection.id_channel_connection
    ) == "token-baru"


def test_update_connection_cannot_activate_second_active_connection(db_session):
    session, _ = db_session
    with transaction(session):
        channel_service.create_connection(session, 1, create_payload())
        inactive = channel_service.create_connection(
            session, 1, create_payload(external_account_id="ext-inactive", is_active=False)
        )
        with pytest.raises(HTTPException) as exc_info:
            channel_service.update_connection(
                session,
                1,
                inactive.id_channel_connection,
                ChannelConnectionUpdate(is_active=True),
            )
        assert exc_info.value.status_code == 409


def test_update_connection_missing_or_other_tenant_returns_404(db_session):
    session, _ = db_session
    with transaction(session):
        conn_a = channel_service.create_connection(session, 1, create_payload())

    with pytest.raises(HTTPException) as exc_info:
        channel_service.update_connection(
            session,
            2,
            conn_a.id_channel_connection,
            ChannelConnectionUpdate(phone_number_id="phone-2"),
        )
    assert exc_info.value.status_code == 404


def test_response_schema_excludes_access_token(db_session):
    session, _ = db_session
    with transaction(session):
        connection = channel_service.create_connection(session, 1, create_payload())

    assert "access_token" not in ChannelConnectionResponse.model_fields
    body = ChannelConnectionResponse.model_validate(connection).model_dump_json()
    assert "whatsapp-token-rahasia" not in body


def test_db_partial_index_blocks_two_active_connections_for_same_tenant(db_session):
    session, _ = db_session
    with transaction(session):
        channel = channel_service.get_or_create_whatsapp_channel(session)
        session.add(ChannelConnection(
            id_tenant=1, id_channel=channel.id_channel,
            external_account_id="ext-a", phone_number_id="p1",
            access_token="t1", is_active=True,
        ))
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.add(ChannelConnection(
                    id_tenant=1, id_channel=channel.id_channel,
                    external_account_id="ext-b", phone_number_id="p2",
                    access_token="t2", is_active=True,
                ))
                session.flush()

    assert session.query(func.count(ChannelConnection.id_channel_connection)).scalar() == 1


def test_db_unique_constraint_blocks_shared_external_account(db_session):
    session, _ = db_session
    with transaction(session):
        channel = channel_service.get_or_create_whatsapp_channel(session)
        session.add(ChannelConnection(
            id_tenant=1, id_channel=channel.id_channel,
            external_account_id="ext-shared", phone_number_id="p1",
            access_token="t1", is_active=True,
        ))
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.add(ChannelConnection(
                    id_tenant=2, id_channel=channel.id_channel,
                    external_account_id="ext-shared", phone_number_id="p2",
                    access_token="t2", is_active=True,
                ))
                session.flush()

    assert session.query(func.count(ChannelConnection.id_channel_connection)).scalar() == 1


def test_db_unique_constraint_blocks_duplicate_whatsapp_channel(db_session):
    session, _ = db_session
    with transaction(session):
        channel = channel_service.get_or_create_whatsapp_channel(session)
        with pytest.raises(IntegrityError):
            with session.begin_nested():
                session.add(Channel(channel_name="WHATSAPP"))
                session.flush()

    assert session.query(func.count(Channel.id_channel)).scalar() == 1
    assert session.query(Channel).first().id_channel == channel.id_channel


def test_get_or_create_recovers_from_concurrent_channel_insert(db_session, monkeypatch):
    session, _ = db_session
    with transaction(session):
        existing = channel_service.get_or_create_whatsapp_channel(session)

    original_find = channel_service._find_whatsapp_channel
    calls = 0

    def stale_find(db):
        nonlocal calls
        calls += 1
        if calls == 1:
            return None
        return original_find(db)

    monkeypatch.setattr(channel_service, "_find_whatsapp_channel", stale_find)

    with transaction(session):
        channel = channel_service.get_or_create_whatsapp_channel(session)

    assert channel.id_channel == existing.id_channel
    assert session.query(func.count(Channel.id_channel)).scalar() == 1
