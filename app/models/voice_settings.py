# app/models/voice_settings.py
from sqlalchemy import Column, String, Float, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database import Base
import uuid


class VoiceSettings(Base):
    """Voice settings model for per-book TTS configuration"""
    __tablename__ = "voice_settings"

    # Primary key
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Foreign key to Book
    book_id = Column(String(36), ForeignKey("books.id", ondelete="CASCADE"), nullable=False)

    # Voice configuration
    voice_id = Column(String(200), nullable=False)  # TTS voice identifier
    speed = Column(Float, default=1.0, nullable=False)  # 0.5 - 2.0
    pitch = Column(Float, default=1.0, nullable=False)  # 0.5 - 2.0
    volume = Column(Float, default=0.8, nullable=False)  # 0.0 - 1.0

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)

    def __repr__(self):
        return f"<VoiceSettings(book_id={self.book_id}, voice={self.voice_id}, speed={self.speed})>"
