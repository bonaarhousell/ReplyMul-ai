from pydantic import BaseModel

from backend.app.schemas.schemas_tenant import TenantCreate, TenantResponse
from backend.app.schemas.schemas_user import UserCreate, UserResponse


class RegisterRequest(BaseModel):
    tenant: TenantCreate
    owner: UserCreate


class RegisterResponse(BaseModel):
    tenant: TenantResponse
    user: UserResponse


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"