from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class TenantCreate(BaseModel):
    tenant_name: str = Field(min_length=3, max_length=150)
    business_type:Literal[
        "T-Shirts",
        "Pants",
        "Dress Shirts",
        "Sweatshirts",
        "Headwear",
        "Outerwear",
        "Mix Clothing"
    ]
    email: EmailStr


class TenantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    business_type: str
    email: str
    phone_number: str