# app/api/voices.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import logging
from app.database import get_db
from app.models.book import Book
from app.models.voice_settings import VoiceSettings
from app.models.schemas import (
    VoicesListResponse,
    VoiceInfo,
    VoiceSettingsCreate,
    VoiceSettingsUpdate,
    VoiceSettingsResponse
)
from app.services.tts_service import tts_service
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/voices", response_model=VoicesListResponse)
async def list_voices():
    """
    Get list of available TTS voices.
    """
    try:
        voices = tts_service.get_voices()

        voice_list = [
            VoiceInfo(
                id=v["id"],
                name=v["name"],
                language=v["language"],
                gender=v.get("gender")
            )
            for v in voices
        ]

        return VoicesListResponse(
            voices=voice_list,
            total=len(voice_list)
        )

    except Exception as e:
        logger.error(f"Error listing voices: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving voices: {str(e)}")


@router.get("/books/{book_id}/voice-settings", response_model=VoiceSettingsResponse)
async def get_voice_settings(book_id: str, db: AsyncSession = Depends(get_db)):
    """
    Get voice settings for a specific book.

    - **book_id**: Book ID
    """
    try:
        # Check if book exists
        book_result = await db.execute(select(Book).where(Book.id == book_id))
        book = book_result.scalar_one_or_none()

        if not book:
            raise HTTPException(status_code=404, detail="Book not found")

        # Get voice settings
        settings_result = await db.execute(
            select(VoiceSettings).where(VoiceSettings.book_id == book_id)
        )
        voice_settings = settings_result.scalar_one_or_none()

        if not voice_settings:
            # Return default settings
            voices = tts_service.get_voices()
            default_voice_id = voices[0]["id"] if voices else "default"

            return VoiceSettingsResponse(
                id="default",
                book_id=book_id,
                voice_id=default_voice_id,
                speed=1.0,
                pitch=1.0,
                volume=settings.DEFAULT_VOLUME,
                created_at=book.upload_date,
                updated_at=None
            )

        return voice_settings

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting voice settings: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving voice settings: {str(e)}")


@router.post("/books/{book_id}/voice-settings", response_model=VoiceSettingsResponse, status_code=201)
async def create_or_update_voice_settings(
    book_id: str,
    settings_data: VoiceSettingsCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Create or update voice settings for a book.

    - **book_id**: Book ID
    - **settings_data**: Voice settings configuration
    """
    try:
        # Check if book exists
        book_result = await db.execute(select(Book).where(Book.id == book_id))
        book = book_result.scalar_one_or_none()

        if not book:
            raise HTTPException(status_code=404, detail="Book not found")

        # Check if settings already exist
        existing_result = await db.execute(
            select(VoiceSettings).where(VoiceSettings.book_id == book_id)
        )
        existing_settings = existing_result.scalar_one_or_none()

        if existing_settings:
            # Update existing settings
            existing_settings.voice_id = settings_data.voice_id
            existing_settings.speed = settings_data.speed
            existing_settings.pitch = settings_data.pitch
            existing_settings.volume = settings_data.volume
            await db.commit()
            await db.refresh(existing_settings)
            return existing_settings
        else:
            # Create new settings
            voice_settings = VoiceSettings(
                book_id=book_id,
                voice_id=settings_data.voice_id,
                speed=settings_data.speed,
                pitch=settings_data.pitch,
                volume=settings_data.volume
            )
            db.add(voice_settings)
            await db.commit()
            await db.refresh(voice_settings)
            return voice_settings

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating/updating voice settings: {e}")
        raise HTTPException(status_code=500, detail=f"Error saving voice settings: {str(e)}")


@router.patch("/books/{book_id}/voice-settings", response_model=VoiceSettingsResponse)
async def update_voice_settings_partial(
    book_id: str,
    settings_data: VoiceSettingsUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Partially update voice settings for a book.

    - **book_id**: Book ID
    - **settings_data**: Voice settings to update (only provided fields will be updated)
    """
    try:
        # Check if book exists
        book_result = await db.execute(select(Book).where(Book.id == book_id))
        book = book_result.scalar_one_or_none()

        if not book:
            raise HTTPException(status_code=404, detail="Book not found")

        # Get existing settings
        settings_result = await db.execute(
            select(VoiceSettings).where(VoiceSettings.book_id == book_id)
        )
        voice_settings = settings_result.scalar_one_or_none()

        if not voice_settings:
            raise HTTPException(status_code=404, detail="Voice settings not found. Create settings first.")

        # Update only provided fields
        if settings_data.voice_id is not None:
            voice_settings.voice_id = settings_data.voice_id
        if settings_data.speed is not None:
            voice_settings.speed = settings_data.speed
        if settings_data.pitch is not None:
            voice_settings.pitch = settings_data.pitch
        if settings_data.volume is not None:
            voice_settings.volume = settings_data.volume

        await db.commit()
        await db.refresh(voice_settings)

        return voice_settings

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating voice settings: {e}")
        raise HTTPException(status_code=500, detail=f"Error updating voice settings: {str(e)}")
