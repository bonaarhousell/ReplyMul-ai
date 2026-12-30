from sqlalchemy import ForeignKey, String, DateTime, Boolean, UniqueConstraint
import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import datetime
from backend.app.database.setup_db import Base


'''
    #Core Database
                '''

class Tenant(Base):
    __tablename__ = "tenants"

    id_tenant: Mapped[int] = mapped_column(primary_key=True,autoincrement=True)

    name_tenant: Mapped[str] = mapped_column(String(150),nullable=False)
    business_type: Mapped[str | None] = mapped_column(String(100),nullable=True)
    email: Mapped[str | None] = mapped_column(String(255),nullable=True)
    phone_number: Mapped[str | None] = mapped_column(String(30),nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now())


class User(Base):
    __tablename__ = "users"

    id_user: Mapped[int] = mapped_column(primary_key=True,autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"),nullable=False)

    username: Mapped[str] = mapped_column(String(100),nullable=False)
    email: Mapped[str] = mapped_column(String(255),unique=True,nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255),nullable=True)
    google_id: Mapped[str | None] = mapped_column(String(255),unique=True,nullable=True)
    role: Mapped[str] = mapped_column(String(20),default="STAFF",nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean,default=True,server_default=sa.true(),nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    __table_args__ = (UniqueConstraint("id_tenant", "id_user", name="uq_user_tenant_user"),)

class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    id_subs_plan:Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    name_subs_plan: Mapped[str] = mapped_column(String(50), unique=True)
    price: Mapped[int] = mapped_column(nullable=False)
    message_limit: Mapped[int] = mapped_column(nullable=False)
    description: Mapped[str]

class Subscription(Base):
    __tablename__ = "subscriptions"

    id_subs: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"))
    id_plan: Mapped[int] = mapped_column(ForeignKey("subscription_plans.id_subs_plan"))
    status_subs: Mapped[str] = mapped_column(String(30), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))