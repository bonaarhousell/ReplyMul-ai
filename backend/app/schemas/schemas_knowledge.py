from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.schemas_common import PatchSchema

DocumentType = Literal["FAQ", "POLICY", "PRODUCT_INFO", "GUIDE"]


class KnowledgeBaseCreate(BaseModel):
    name_knowledge: str = Field(min_length=2, max_length=150)


class KnowledgeBaseUpdate(PatchSchema):
    name_knowledge: str | None = Field(default=None, min_length=2, max_length=150)


class KnowledgeBaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_knowledge_base: int
    id_tenant: int
    name_knowledge: str
    created_at: datetime


class KnowledgeDocumentCreate(BaseModel):
    id_knowledge_base: int
    title_knowledge: str = Field(min_length=1, max_length=255)
    content_knowledge: str = Field(min_length=1)
    document_type: DocumentType = "FAQ"


class KnowledgeDocumentUpdate(PatchSchema):
    title_knowledge: str | None = Field(default=None, min_length=1, max_length=255)
    content_knowledge: str | None = Field(default=None, min_length=1)
    document_type: DocumentType | None = None


class KnowledgeDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_knowledge_document: int
    id_knowledge_base: int
    title_knowledge: str
    content_knowledge: str
    document_type: str
    created_at: datetime
    updated_at: datetime
