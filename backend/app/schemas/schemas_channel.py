from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.schemas_common import PatchSchema

ChannelName = Literal["WHATSAPP"]


class ChannelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_channel: int
    channel_name: str


class ChannelConnectionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_account_id: str = Field(min_length=1, max_length=255)
    phone_number_id: str = Field(min_length=1, max_length=255)
    access_token: str = Field(min_length=1)
    is_active: bool = True


class ChannelConnectionUpdate(PatchSchema):
    external_account_id: str | None = Field(default=None, min_length=1, max_length=255)
    phone_number_id: str | None = Field(default=None, min_length=1, max_length=255)
    access_token: str | None = Field(default=None, min_length=1)
    is_active: bool | None = None


class ChannelConnectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_channel_connection: int
    id_tenant: int
    id_channel: int
    external_account_id: str
    phone_number_id: str
    is_active: bool
    created_at: datetime
