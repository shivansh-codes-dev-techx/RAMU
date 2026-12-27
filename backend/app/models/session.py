from sqlalchemy import Column, DateTime, Integer, String, ForeignKey
from datetime import datetime, timezone

from app.database.session import Base


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True)
    session_id = Column(String(64), unique=True, index=True, nullable=False)
    token_hash = Column(String(64), nullable=False)
    account_id = Column(Integer, ForeignKey("farmer_accounts.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
