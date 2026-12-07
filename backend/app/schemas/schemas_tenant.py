from pydantic import BaseModel, Field, EmailStr
from typing import Literal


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
