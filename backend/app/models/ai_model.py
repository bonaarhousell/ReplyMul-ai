from sqlalchemy import ForeignKey, String, DateTime, Boolean, ForeignKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import datetime
from backend.app.database.setup_db import Base


'''
    #AI Management
                '''

class AiAgent(Base):
    __tablename__ = "ai_agents"

    id_ai_agent : Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tenant: Mapped[int] = mapped_column(ForeignKey("tenants.id_tenant"))
    name_ai_agent: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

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
    id_conversation: Mapped[int] = mapped_column(nullable=False)
    model: Mapped[str] = mapped_column(String(100))
    input_token: Mapped[int]
    output_token: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (ForeignKeyConstraint(["id_tenant", "id_conversation"],
                                           ["conversations.id_tenant",
                                            "conversations.id_conversation"],
                                           name="fk_ai_usage_log_tenant_conversation"),)