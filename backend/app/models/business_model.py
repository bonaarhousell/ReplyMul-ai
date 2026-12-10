from sqlalchemy import ForeignKey, String, DateTime, Boolean, Numeric
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import datetime
from decimal import Decimal
from backend.app.database.setup_db import Base


'''
    #Business Information
                        '''

class ProductCategorie(Base):
    __tablename__ = "product_categories"

    id_product_categorie: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"))
    name_product_categorie: Mapped[str] = mapped_column(String(100), nullable=False)

class Product(Base):
    __tablename__ = "products"

    id_product: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"))
    id_product_categorie: Mapped[int] = mapped_column(ForeignKey("product_categories.id_product_categorie"))
    name_product: Mapped[str] = mapped_column(String(200), nullable=False)
    description_product: Mapped[str]
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProductVariant(Base):
    __tablename__ = "product_variants"

    id_product_variant: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_product: Mapped[int] = mapped_column(ForeignKey("products.id_product"))
    sku: Mapped[str] = mapped_column(String(100), unique=True)
    size: Mapped[str] = mapped_column(String(30))
    color: Mapped[str] = mapped_column(String(50))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    stock: Mapped[int] = mapped_column(nullable=False)