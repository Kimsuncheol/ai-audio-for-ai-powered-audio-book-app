# app/models/book.py
from sqlalchemy import Column, String, Integer, Text, DateTime, Enum, JSON
from sqlalchemy.sql import func
from app.database import Base
import uuid
import enum


class PDFType(str, enum.Enum):
    """PDF type enumeration"""
    TEXT = "text"
    SCANNED = "scanned"
    MIXED = "mixed"


class ProcessingStatus(str, enum.Enum):
    """Processing status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Book(Base):
    """Book model for storing PDF book information"""
    __tablename__ = "books"

    # Primary key
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # File information
    title = Column(String(500), nullable=False)
    filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_size = Column(Integer, nullable=False)  # bytes

    # PDF processing
    pdf_type = Column(Enum(PDFType), nullable=True)
    text_content = Column(Text, nullable=True)  # For small books
    text_file_path = Column(String(1000), nullable=True)  # For large books

    # Metadata
    total_pages = Column(Integer, nullable=True)
    total_characters = Column(Integer, nullable=True)
    chapters = Column(JSON, nullable=True)  # Array of chapter objects

    # Status
    processing_status = Column(
        Enum(ProcessingStatus),
        default=ProcessingStatus.PENDING,
        nullable=False
    )
    error_message = Column(Text, nullable=True)

    # Timestamps
    upload_date = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_accessed = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)

    def __repr__(self):
        return f"<Book(id={self.id}, title={self.title}, status={self.processing_status})>"
