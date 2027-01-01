from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field

Role = Literal["OWNER", "STAFF"]


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=20)
    email: EmailStr
    password: str = Field(min_length=8)


class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=20)
    role: Role | None = None
    is_active: bool | None = None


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
