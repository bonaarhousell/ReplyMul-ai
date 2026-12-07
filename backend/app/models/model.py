from sqlalchemy import ForeignKey, String, DateTime, Boolean, Numeric
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import datetime
from decimal import Decimal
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
    is_active: Mapped[bool] = mapped_column(Boolean,default=True,nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())

class Subscription_plan(Base):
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
    expired_at: Mapped[datetime]


'''
    #Communication Module
                        '''

class Channel(Base):
    __tablename__ = "channels"

    id_channel: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    channel_name: Mapped[str] = mapped_column(String(50), unique=True)

class ChannelConnection(Base):
    __tablename__ = "channel_connections"

    id_channel_connection: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"))
    id_channel: Mapped[int] = mapped_column(ForeignKey("channels.id_channel"))

    external_account_id: Mapped[str] = mapped_column(String(255))
    phone_number_id: Mapped[str] = mapped_column(String(255))
    access_token: Mapped[str]
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Contact(Base):
    __tablename__ = "contacts"

    id_contact: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"))

    external_id: Mapped[str] = mapped_column(String(255))
    contact_name: Mapped[str] = mapped_column(String(150))
    phone_number: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Conversation(Base):
    __tablename__ = "conversations"

    id_conversation: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"))
    id_contact: Mapped[int] = mapped_column(ForeignKey("contacts.id_contact"))
    id_channel_connection: Mapped[int] = mapped_column(ForeignKey("channel_connections.id_channel_connection"))

    status_conversation: Mapped[str] = mapped_column(String(30), nullable=False)
    assigned_to: Mapped[int] = mapped_column(ForeignKey("users.id_user"))
    ai_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),onupdate=func.now())

class Message(Base): 
    __tablename__ = "messages"

    id_message: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_conversation: Mapped[int] = mapped_column(ForeignKey("conversations.id_conversation"))

    sender_type: Mapped[str] = mapped_column(String(30), nullable=False)
    content: Mapped[str] = mapped_column(nullable=False)
    external_message_id: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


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
    id_categorie: Mapped[int] = mapped_column(ForeignKey("product_categories.id_product_categorie"))
    name_product: Mapped[str] = mapped_column(String(200), nullable=False)
    description_product: Mapped[str]
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProductVariant(Base):
    __tablename__ = "product_variants"

    id_product_variant: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_product: Mapped[int] = mapped_column(ForeignKey("products.id_product"))
    sku: Mapped[str] = mapped_column(String(100))
    size: Mapped[str] = mapped_column(String(30), unique=True)
    color: Mapped[str] = mapped_column(String(50))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    stock: Mapped[int] = mapped_column(nullable=False)


'''
    #AI Management
                '''

class AiAgent(Base):
    __tablename__ = "ai_agents"

    id_ai_agent : Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"))
    name_ai_agent: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False)

class AiConfiguration(Base):
    __tablename__ = "ai_configurations"

    id_ai_config: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_ai_agent: Mapped[int] = mapped_column(ForeignKey("ai_agents.id_ai_agent"))
    personality: Mapped[str]
    response_language: Mapped[str] = mapped_column(String(30), nullable=False)
    response_style: Mapped[str] = mapped_column(String(50))
    business_instruction: Mapped[str]
    human_handoff_rules: Mapped[str]

class AiUsageLog(Base):
    __tablename__ = "ai_usage_logs"

    id_ai_usage_log: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"))
    id_conversation: Mapped[int] = mapped_column(ForeignKey("conversations.id_conversation"))
    model: Mapped[str] = mapped_column(String(100))
    input_token: Mapped[int]
    output_token: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())