from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from backend.app.schemas.schemas_common import PatchSchema

Role = Literal["OWNER", "STAFF"]


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=20)
    email: EmailStr
    password: str = Field(min_length=8)


class UserProfileUpdate(PatchSchema):
    username: str | None = Field(default=None, min_length=3, max_length=20)
    email: EmailStr | None = None


class UserRoleUpdate(PatchSchema):
    role: Role


class GoogleAuthRequest(BaseModel):
    id_token: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_user: int
    id_tenant: int
    username: str
    email: str
    role: str
    is_active: bool
