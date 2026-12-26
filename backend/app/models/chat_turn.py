from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String, Text

from app.database.session import Base


class ChatTurn(Base):
    """One remembered conversation entry; only the last few are loaded as chat context."""

    __tablename__ = "chat_turns"

    id = Column(Integer, primary_key=True)
    session_id = Column(String(64), index=True, nullable=False)
    entry = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
