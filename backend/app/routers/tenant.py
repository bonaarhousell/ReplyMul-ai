from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.transaction import transaction
from backend.app.database.setup_db import get_db
from backend.app.models.core_model import User
from backend.app.schemas.schemas_tenant import TenantResponse, TenantUpdate
from backend.app.services import security, tenant_service

router = APIRouter(prefix="/api/v1/tenants", tags=["tenants"])


@router.get("/me", response_model=TenantResponse)
def get_my_tenant(
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    tenant = tenant_service.get_tenant(db, current_user.id_tenant)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant


@router.patch("/me", response_model=TenantResponse)
def update_my_tenant(
    payload: TenantUpdate,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    with transaction(db):
        return tenant_service.update_tenant(db, current_user.id_tenant, payload)
