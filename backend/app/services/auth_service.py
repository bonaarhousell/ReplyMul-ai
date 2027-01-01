from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models.core_model import Tenant, User
from backend.app.schemas.schemas_auth import LoginRequest, RegisterRequest
from backend.app.services import security, tenant_service, user_service


def register(db: Session, payload: RegisterRequest) -> tuple[Tenant, User]:
    try:
        tenant = tenant_service.create_tenant(db, payload.tenant)
        owner = user_service.create_user(
            db,
            id_tenant=tenant.id_tenant,
            payload=payload.owner,
            role="OWNER",
        )
        db.commit()
        return tenant, owner
    except Exception:
        db.rollback()
        raise


def login(db: Session, payload: LoginRequest) -> str:
    user = db.query(User).filter(User.email == payload.email).first()
    if (
        not user
        or not user.is_active
        or not user_service.verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return security.create_access_token(user.id_user)
