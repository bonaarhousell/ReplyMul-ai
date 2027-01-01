from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.schemas_common import PatchSchema

SubscriptionStatus = Literal["ACTIVE", "TRIAL", "EXPIRED", "CANCELLED"]
PaymentStatus = Literal["PAID", "FAILED", "EXPIRED", "REFUNDED"]


class SubscriptionPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_subs_plan: int
    name_subs_plan: str
    price: int
    message_limit: int
    description: str


class SubscriptionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_plan: int


class SubscriptionInternalCreate(BaseModel):
    id_tenant: int
    id_plan: int
    status_subs: SubscriptionStatus
    expired_at: datetime
    started_at: datetime | None = None


class SubscriptionInternalUpdate(PatchSchema):
    id_plan: int | None = None
    status_subs: SubscriptionStatus | None = None
    started_at: datetime | None = None
    expired_at: datetime | None = None


class PaymentWebhookPayload(BaseModel):
    event: str = Field(min_length=1, max_length=100)
    external_reference: str = Field(min_length=1, max_length=255)
    status: PaymentStatus
    amount: int | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, max_length=10)
    paid_at: datetime | None = None


class SubscriptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_subs: int
    id_tenant: int
    id_plan: int
    status_subs: str
    started_at: datetime
    expired_at: datetime
