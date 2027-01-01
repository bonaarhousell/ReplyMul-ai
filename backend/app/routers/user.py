from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.transaction import transaction
from backend.app.database.setup_db import get_db
from backend.app.models.core_model import User
from backend.app.schemas.schemas_common import ListResponse, PaginationParams
from backend.app.schemas.schemas_user import (
    UserProfileUpdate,
    UserResponse,
    UserRoleUpdate,
)
from backend.app.services import security, user_service

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(security.get_current_user)):
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_my_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    with transaction(db):
        return user_service.update_user_profile(
            db, current_user.id_user, current_user.id_tenant, payload
        )


@router.get("", response_model=ListResponse[UserResponse])
def list_tenant_users(
    pagination: PaginationParams = Depends(),
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    items = user_service.list_users(
        db, current_user.id_tenant, limit=pagination.limit, offset=pagination.offset
    )
    return ListResponse[UserResponse](
        items=items,
        total=user_service.count_users(db, current_user.id_tenant),
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.get("/{id_user}", response_model=UserResponse)
def get_tenant_user(
    id_user: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    user = user_service.get_user(db, id_user, current_user.id_tenant)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{id_user}/role", response_model=UserResponse)
def change_user_role(
    id_user: int,
    payload: UserRoleUpdate,
    current_user: User = Depends(security.require_owner),
    db: Session = Depends(get_db),
):
    with transaction(db):
        return user_service.update_user_role(
            db,
            id_user,
            current_user.id_tenant,
            payload,
            actor_id_user=current_user.id_user,
        )
