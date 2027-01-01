from typing import ClassVar, Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from backend.app.schemas.schemas_common import PatchSchema

BusinessType = Literal[
    "T-Shirts",
    "Pants",
    "Dress Shirts",
    "Sweatshirts",
    "Headwear",
    "Outerwear",
    "Mix Clothing",
]


class TenantCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name_tenant: str = Field(min_length=3, max_length=150)
    business_type: BusinessType
    email: EmailStr
    phone_number: str | None = Field(default=None, max_length=30)


class TenantUpdate(PatchSchema):
    nullable_fields: ClassVar[set[str]] = {"business_type", "email", "phone_number"}

    name_tenant: str | None = Field(default=None, min_length=3, max_length=150)
    business_type: BusinessType | None = None
    email: EmailStr | None = None
    phone_number: str | None = Field(default=None, max_length=30)


class TenantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_tenant: int
    name_tenant: str
    business_type: str | None
    email: str | None
    phone_number: str | None
