from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.transaction import transaction
from backend.app.database.setup_db import get_db
from backend.app.models.core_model import User
from backend.app.schemas.schemas_channel import (
    ChannelConnectionCreate,
    ChannelConnectionResponse,
    ChannelConnectionUpdate,
)
from backend.app.schemas.schemas_common import ListResponse, PaginationParams
from backend.app.services import channel_service, security

router = APIRouter(prefix="/api/v1/channels", tags=["channels"])


@router.post(
    "/connections",
    response_model=ChannelConnectionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_connection(
    payload: ChannelConnectionCreate,
    current_user: User = Depends(security.require_owner),
    db: Session = Depends(get_db),
):
    with transaction(db):
        return channel_service.create_connection(
            db, current_user.id_tenant, payload
        )


@router.get("/connections", response_model=ListResponse[ChannelConnectionResponse])
def list_connections(
    pagination: PaginationParams = Depends(),
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    items = channel_service.list_connections(
        db, current_user.id_tenant, limit=pagination.limit, offset=pagination.offset
    )
    return ListResponse[ChannelConnectionResponse](
        items=items,
        total=channel_service.count_connections(db, current_user.id_tenant),
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.get(
    "/connections/{id_channel_connection}",
    response_model=ChannelConnectionResponse,
)
def get_connection(
    id_channel_connection: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    connection = channel_service.get_connection(
        db, current_user.id_tenant, id_channel_connection
    )
    if not connection:
        raise HTTPException(status_code=404, detail="Channel connection not found")
    return connection


@router.patch(
    "/connections/{id_channel_connection}",
    response_model=ChannelConnectionResponse,
)
def update_connection(
    id_channel_connection: int,
    payload: ChannelConnectionUpdate,
    current_user: User = Depends(security.require_owner),
    db: Session = Depends(get_db),
):
    with transaction(db):
        return channel_service.update_connection(
            db, current_user.id_tenant, id_channel_connection, payload
        )
