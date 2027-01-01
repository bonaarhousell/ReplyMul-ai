from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.schemas_common import PatchSchema


class ProductCategoryCreate(BaseModel):
    name_product_categorie: str = Field(min_length=2, max_length=100)


class ProductCategoryUpdate(PatchSchema):
    name_product_categorie: str | None = Field(default=None, min_length=2, max_length=100)


class ProductCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_product_categorie: int
    name_product_categorie: str


class ProductCreate(BaseModel):
    id_product_categorie: int
    name_product: str = Field(min_length=2, max_length=200)
    description_product: str = Field(min_length=1)
    is_active: bool = False


class ProductUpdate(PatchSchema):
    id_product_categorie: int | None = None
    name_product: str | None = Field(default=None, min_length=2, max_length=200)
    description_product: str | None = Field(default=None, min_length=1)
    is_active: bool | None = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_product: int
    id_tenant: int
    id_product_categorie: int
    name_product: str
    description_product: str
    is_active: bool
    created_at: datetime


class ProductVariantCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=100)
    size: str = Field(min_length=1, max_length=30)
    color: str = Field(min_length=1, max_length=50)
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    stock: int = Field(ge=0)


class ProductVariantUpdate(PatchSchema):
    sku: str | None = Field(default=None, min_length=1, max_length=100)
    size: str | None = Field(default=None, min_length=1, max_length=30)
    color: str | None = Field(default=None, min_length=1, max_length=50)
    price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    stock: int | None = Field(default=None, ge=0)


class ProductVariantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_product_variant: int
    id_product: int
    sku: str
    size: str
    color: str
    price: Decimal
    stock: int


class ProductWithVariantsResponse(ProductResponse):
    variants: list[ProductVariantResponse] = Field(default_factory=list)
