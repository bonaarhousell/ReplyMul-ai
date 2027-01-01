from datetime import datetime
from typing import ClassVar, Literal
from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.schemas_common import PatchSchema

ConversationStatus = Literal["OPEN", "HANDOFF", "CLOSED"]
SenderType = Literal["CUSTOMER", "AI", "AGENT"]


class ContactCreate(BaseModel):
    id_channel_connection: int
    external_id: str = Field(min_length=1, max_length=255)
    contact_name: str | None = Field(default=None, max_length=150)
    phone_number: str = Field(min_length=1, max_length=30)


class ContactUpdate(PatchSchema):
    nullable_fields: ClassVar[set[str]] = {"contact_name"}

    contact_name: str | None = Field(default=None, max_length=150)
    phone_number: str | None = Field(default=None, min_length=1, max_length=30)


class ContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_contact: int
    id_channel_connection: int
    id_tenant: int
    external_id: str
    contact_name: str | None
    phone_number: str
    created_at: datetime


class ConversationCreate(BaseModel):
    id_contact: int
    status_conversation: ConversationStatus = "OPEN"
    ai_enabled: bool = True


class ConversationUpdate(PatchSchema):
    nullable_fields: ClassVar[set[str]] = {"assigned_to"}

    status_conversation: ConversationStatus | None = None
    assigned_to: int | None = None
    ai_enabled: bool | None = None


class ConversationHandoffRequest(BaseModel):
    assigned_to: int | None = None


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_conversation: int
    id_tenant: int
    id_contact: int
    assigned_to: int | None
    status_conversation: str
    ai_enabled: bool
    created_at: datetime
    updated_at: datetime


class CustomerMessageWebhook(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_message_id: str = Field(min_length=1, max_length=255)
    external_contact_id: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)


class AgentMessageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1)


class AiMessageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1)


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_message: int
    id_conversation: int
    sender_type: SenderType
    content: str
    external_message_id: str | None
    created_at: datetime


class ConversationWithMessagesResponse(ConversationResponse):
    messages: list[MessageResponse] = Field(default_factory=list)
