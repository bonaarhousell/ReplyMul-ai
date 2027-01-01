from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

SubscriptionStatus = Literal["ACTIVE", "TRIAL", "EXPIRED", "CANCELLED"]


class SubscriptionPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_subs_plan: int
    name_subs_plan: str
    price: int
    message_limit: int
    description: str


class SubscriptionCreate(BaseModel):
    id_plan: int
    status_subs: SubscriptionStatus = "ACTIVE"
    expired_at: datetime


class SubscriptionUpdate(BaseModel):
    status_subs: SubscriptionStatus | None = None
    expired_at: datetime | None = None


class SubscriptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_subs: int
    id_tenant: int
    id_plan: int
    status_subs: str
    started_at: datetime
    expired_at: datetime
