from sqlalchemy import ForeignKey, String, DateTime, Boolean, UniqueConstraint, ForeignKeyConstraint, Index, text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import datetime
from backend.app.database.setup_db import Base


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
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"), nullable=False)
    id_channel: Mapped[int] = mapped_column(ForeignKey("channels.id_channel"))

    __table_args__ = (
        UniqueConstraint("id_channel_connection", "id_tenant", name="uq_channel_connection_tenant"),
        UniqueConstraint("external_account_id", name="uq_channel_connection_external_account"),
        Index(
            "uq_channel_connection_active_tenant_channel",
            "id_tenant",
            "id_channel",
            unique=True,
            postgresql_where=text("is_active = true"),
            sqlite_where=text("is_active = 1"),
        ),
    )
    external_account_id: Mapped[str] = mapped_column(String(255))
    phone_number_id: Mapped[str] = mapped_column(String(255))
    access_token: Mapped[str] 
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Contact(Base):
    __tablename__ = "contacts"

    id_contact: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_channel_connection: Mapped[int] = mapped_column(nullable=False)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"), nullable=False)

    external_id: Mapped[str] = mapped_column(String(255))
    __table_args__ = (ForeignKeyConstraint(["id_channel_connection", "id_tenant"], 
                                           ["channel_connections.id_channel_connection", 
                                            "channel_connections.id_tenant"],
                                            name="fk_contact_channel_connection_tenant"),
                    UniqueConstraint("id_tenant", "id_contact",
                                     name="uq_contact_tenant_contact"),
                    UniqueConstraint("id_tenant", "id_contact", "id_channel_connection",
                                     name="uq_contact_tenant_contact_channel"),
                    UniqueConstraint("id_tenant", "id_channel_connection", "external_id",
                                     name="uq_contact_tenant_channel_external"))
    contact_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    phone_number: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Conversation(Base):
    __tablename__ = "conversations"

    id_conversation: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"), nullable=False)
    id_contact: Mapped[int] = mapped_column(nullable=False)
    assigned_to: Mapped[int | None] = mapped_column(nullable=True)

    __table_args__ = (ForeignKeyConstraint(["id_tenant", "id_contact"],
                                           ["contacts.id_tenant", "contacts.id_contact"],
                                           name="fk_conversation_tenant_contact"),
                      ForeignKeyConstraint(["id_tenant", "assigned_to"],
                                           ["users.id_tenant", "users.id_user"],
                                           name="fk_conversation_tenant_assigned_to"),
                      UniqueConstraint("id_tenant", "id_conversation",
                                       name="uq_conversation_tenant_conversation"))
    status_conversation: Mapped[str] = mapped_column(String(30), nullable=False)
    ai_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),onupdate=func.now())

class Message(Base): 
    __tablename__ = "messages"

    id_message: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_conversation: Mapped[int] = mapped_column(ForeignKey("conversations.id_conversation"))

    sender_type: Mapped[str] = mapped_column(String(30), nullable=False)
    content: Mapped[str] = mapped_column(nullable=False)
    external_message_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())