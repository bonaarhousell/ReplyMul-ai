from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models.core_model import Tenant
from backend.app.schemas.schemas_tenant import TenantCreate, TenantUpdate


def create_tenant(db: Session, payload: TenantCreate) -> Tenant:
    tenant = Tenant(
        name_tenant=payload.name_tenant,
        business_type=payload.business_type,
        email=payload.email,
        phone_number=payload.phone_number,
    )
    db.add(tenant)
    db.flush()
    return tenant


def get_tenant(db: Session, id_tenant: int) -> Tenant | None:
    return db.query(Tenant).filter(Tenant.id_tenant == id_tenant).first()


def update_tenant(db: Session, id_tenant: int, payload: TenantUpdate) -> Tenant:
    tenant = get_tenant(db, id_tenant)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(tenant, field, value)
    db.flush()
    return tenant
