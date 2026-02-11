# app/models/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.book import PDFType, ProcessingStatus


# Book Schemas
class ChapterInfo(BaseModel):
    """Chapter information"""
    number: int
    title: str
    start_position: int  # character offset
    end_position: int
    start_page: Optional[int] = None
    end_page: Optional[int] = None


class BookBase(BaseModel):
    """Base book schema"""
    title: str
    filename: str


class BookCreate(BookBase):
    """Schema for creating a book"""
    pass


class BookResponse(BookBase):
    """Schema for book response"""
    id: str
    file_size: int
    pdf_type: Optional[PDFType]
    total_pages: Optional[int]
    total_characters: Optional[int]
    chapters: Optional[List[Dict[str, Any]]]
    processing_status: ProcessingStatus
    error_message: Optional[str]
    upload_date: datetime
    last_accessed: Optional[datetime]

    class Config:
        from_attributes = True


class BookListResponse(BaseModel):
    """Schema for list of books"""
    books: List[BookResponse]
    total: int


class BookTextResponse(BaseModel):
    """Schema for book text response"""
    book_id: str
    title: str
    text: str
    total_characters: int


class BookStatusResponse(BaseModel):
    """Schema for book processing status"""
    book_id: str
    status: ProcessingStatus
    error_message: Optional[str]
    progress_percent: Optional[float]


# Voice Settings Schemas
class VoiceSettingsBase(BaseModel):
    """Base voice settings schema"""
    voice_id: str
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    pitch: float = Field(default=1.0, ge=0.5, le=2.0)
    volume: float = Field(default=0.8, ge=0.0, le=1.0)


class VoiceSettingsCreate(VoiceSettingsBase):
    """Schema for creating voice settings"""
    pass


class VoiceSettingsUpdate(BaseModel):
    """Schema for updating voice settings"""
    voice_id: Optional[str] = None
    speed: Optional[float] = Field(default=None, ge=0.5, le=2.0)
    pitch: Optional[float] = Field(default=None, ge=0.5, le=2.0)
    volume: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class VoiceSettingsResponse(VoiceSettingsBase):
    """Schema for voice settings response"""
    id: str
    book_id: str
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


# Voice Schemas
class VoiceInfo(BaseModel):
    """Voice information schema"""
    id: str
    name: str
    language: str
    gender: Optional[str]


class VoicesListResponse(BaseModel):
    """Schema for list of available voices"""
    voices: List[VoiceInfo]
    total: int


# Audio Streaming Schemas
class AudioStreamRequest(BaseModel):
    """WebSocket audio stream request"""
    type: str  # "start", "pause", "resume", "seek", "stop"
    book_id: Optional[str] = None
    start_position: Optional[int] = 0
    settings: Optional[VoiceSettingsBase] = None
    position: Optional[int] = None  # for seek


class AudioChunkResponse(BaseModel):
    """Audio chunk response"""
    type: str = "audio_chunk"
    data: str  # base64 encoded audio
    position: int
    duration_ms: int


class AudioMetadataResponse(BaseModel):
    """Audio metadata response"""
    type: str = "metadata"
    current_chapter: Optional[int]
    total_chapters: int
    progress_percent: float


class AudioStatusResponse(BaseModel):
    """Audio status response"""
    type: str = "status"
    status: str  # "playing", "paused", "stopped", "buffering"


class AudioErrorResponse(BaseModel):
    """Audio error response"""
    type: str = "error"
    message: str


# Error Response Schema
class ErrorResponse(BaseModel):
    """Generic error response"""
    detail: str
    status_code: int
