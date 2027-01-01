from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.communication_model import Channel, ChannelConnection
from backend.app.schemas.schemas_channel import (
    ChannelConnectionCreate,
    ChannelConnectionUpdate,
)
from backend.app.services import encryption

WHATSAPP_CHANNEL_NAME = "WHATSAPP"


def _find_whatsapp_channel(db: Session) -> Channel | None:
    return (
        db.query(Channel)
        .filter(Channel.channel_name == WHATSAPP_CHANNEL_NAME)
        .first()
    )


def _flush_with_conflict_check(db: Session) -> None:
    try:
        with db.begin_nested():
            db.flush()
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Conflicting channel connection")


def get_or_create_whatsapp_channel(db: Session) -> Channel:
    channel = _find_whatsapp_channel(db)
    if channel:
        return channel
    try:
        with db.begin_nested():
            channel = Channel(channel_name=WHATSAPP_CHANNEL_NAME)
            db.add(channel)
            db.flush()
    except IntegrityError:
        channel = _find_whatsapp_channel(db)
        if not channel:
            raise
    return channel


def _get_active_connection(
    db: Session, id_tenant: int, id_channel: int
) -> ChannelConnection | None:
    return (
        db.query(ChannelConnection)
        .filter(
            ChannelConnection.id_tenant == id_tenant,
            ChannelConnection.id_channel == id_channel,
            ChannelConnection.is_active.is_(True),
        )
        .first()
    )


def create_connection(
    db: Session, id_tenant: int, payload: ChannelConnectionCreate
) -> ChannelConnection:
    channel = get_or_create_whatsapp_channel(db)
    if payload.is_active and _get_active_connection(db, id_tenant, channel.id_channel):
        raise HTTPException(
            status_code=409, detail="Active WhatsApp connection already exists"
        )

    connection = ChannelConnection(
        id_tenant=id_tenant,
        id_channel=channel.id_channel,
        external_account_id=payload.external_account_id,
        phone_number_id=payload.phone_number_id,
        access_token=encryption.encrypt_token(payload.access_token),
        is_active=payload.is_active,
    )
    db.add(connection)
    _flush_with_conflict_check(db)
    return connection


def get_connection(
    db: Session, id_tenant: int, id_channel_connection: int
) -> ChannelConnection | None:
    return (
        db.query(ChannelConnection)
        .filter(
            ChannelConnection.id_channel_connection == id_channel_connection,
            ChannelConnection.id_tenant == id_tenant,
        )
        .first()
    )


def list_connections(
    db: Session, id_tenant: int, limit: int = 20, offset: int = 0
) -> list[ChannelConnection]:
    return (
        db.query(ChannelConnection)
        .filter(ChannelConnection.id_tenant == id_tenant)
        .order_by(ChannelConnection.id_channel_connection)
        .offset(offset)
        .limit(limit)
        .all()
    )


def count_connections(db: Session, id_tenant: int) -> int:
    return (
        db.query(func.count(ChannelConnection.id_channel_connection))
        .filter(ChannelConnection.id_tenant == id_tenant)
        .scalar()
    )


def update_connection(
    db: Session,
    id_tenant: int,
    id_channel_connection: int,
    payload: ChannelConnectionUpdate,
) -> ChannelConnection:
    connection = get_connection(db, id_tenant, id_channel_connection)
    if not connection:
        raise HTTPException(status_code=404, detail="Channel connection not found")

    data = payload.model_dump(exclude_unset=True)
    if data.get("is_active") is True and not connection.is_active:
        active = _get_active_connection(db, id_tenant, connection.id_channel)
        if active:
            raise HTTPException(
                status_code=409, detail="Active WhatsApp connection already exists"
            )
    if "access_token" in data:
        data["access_token"] = encryption.encrypt_token(data["access_token"])

    for field, value in data.items():
        setattr(connection, field, value)
    _flush_with_conflict_check(db)
    return connection


def get_decrypted_access_token(
    db: Session, id_tenant: int, id_channel_connection: int
) -> str:
    connection = get_connection(db, id_tenant, id_channel_connection)
    if not connection:
        raise HTTPException(status_code=404, detail="Channel connection not found")
    return encryption.decrypt_token(connection.access_token)
