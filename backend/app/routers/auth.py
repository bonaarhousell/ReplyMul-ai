from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.core.transaction import transaction
from backend.app.database.setup_db import get_db
from backend.app.schemas.schemas_auth import (
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
)
from backend.app.services import auth_service

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    with transaction(db):
        tenant, owner = auth_service.register(db, payload)
    return RegisterResponse(tenant=tenant, user=owner)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    access_token = auth_service.login(db, payload)
    return TokenResponse(access_token=access_token)
