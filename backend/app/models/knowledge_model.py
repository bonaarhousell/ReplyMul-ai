from sqlalchemy import ForeignKey, String, DateTime
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import datetime
from backend.app.database.setup_db import Base


'''
    #Knowledge Management
                        '''

class KnowledgeBase(Base):
    __tablename__ = "knowledge_bases"

    id_knowledge_base: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"))

    name_knowledge: Mapped[str] = mapped_column(String(150), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id_knowledge_document: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_knowledge_base: Mapped[int] = mapped_column(ForeignKey("knowledge_bases.id_knowledge_base"))
    title_knowledge: Mapped[str] = mapped_column(String(255), nullable=False)
    content_knowledge: Mapped[str] = mapped_column(nullable=False)
    document_type: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id_knowledge_chunk: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_knowledge_document: Mapped[int] = mapped_column(ForeignKey("knowledge_documents.id_knowledge_document"))

    content: Mapped[str] = mapped_column(nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(384))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())