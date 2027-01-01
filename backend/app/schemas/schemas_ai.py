from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class AiAgentCreate(BaseModel):
    name_ai_agent: str = Field(min_length=2, max_length=100)
    is_active: bool = False


class AiAgentUpdate(BaseModel):
    name_ai_agent: str | None = Field(default=None, min_length=2, max_length=100)
    is_active: bool | None = None


class AiAgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_ai_agent: int
    id_tenant: int
    name_ai_agent: str
    is_active: bool


class AiConfigurationCreate(BaseModel):
    id_ai_agent: int
    personality: str = Field(min_length=1)
    response_language: str = Field(min_length=2, max_length=30)
    response_style: str = Field(min_length=1, max_length=50)
    business_instruction: str = Field(min_length=1)
    human_handoff_rules: str = Field(min_length=1)


class AiConfigurationUpdate(BaseModel):
    personality: str | None = Field(default=None, min_length=1)
    response_language: str | None = Field(default=None, min_length=2, max_length=30)
    response_style: str | None = Field(default=None, min_length=1, max_length=50)
    business_instruction: str | None = Field(default=None, min_length=1)
    human_handoff_rules: str | None = Field(default=None, min_length=1)


class AiConfigurationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_ai_config: int
    id_ai_agent: int
    personality: str
    response_language: str
    response_style: str
    business_instruction: str
    human_handoff_rules: str


class AiUsageLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_ai_usage_log: int
    id_tenant: int
    id_conversation: int
    model: str
    input_token: int
    output_token: int
    created_at: datetime
