# app/services/tts_service.py
import pyttsx3
import logging
import io
import wave
import threading
from typing import Generator, Optional, List
from app.config import settings
from app.utils.exceptions import TTSError

logger = logging.getLogger(__name__)


class TTSService:
    """Service for text-to-speech conversion using pyttsx3"""

    def __init__(self):
        self._engine = None
        self._lock = threading.Lock()
        self._initialize_engine()

    def _initialize_engine(self):
        """Initialize TTS engine"""
        try:
            with self._lock:
                self._engine = pyttsx3.init()
                self._engine.setProperty('rate', settings.DEFAULT_SPEECH_RATE)
                self._engine.setProperty('volume', settings.DEFAULT_VOLUME)
            logger.info("TTS engine initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing TTS engine: {e}")
            raise TTSError(f"Failed to initialize TTS engine: {str(e)}")

    def get_voices(self) -> List[dict]:
        """
        Get list of available voices.

        Returns:
            List of voice dictionaries with id, name, and languages
        """
        try:
            with self._lock:
                voices = self._engine.getProperty('voices')

            voice_list = []
            for i, voice in enumerate(voices):
                voice_info = {
                    "id": voice.id,
                    "name": voice.name,
                    "language": voice.languages[0] if voice.languages else "unknown",
                    "gender": getattr(voice, 'gender', None)
                }
                voice_list.append(voice_info)

            logger.info(f"Found {len(voice_list)} voices")
            return voice_list

        except Exception as e:
            logger.error(f"Error getting voices: {e}")
            raise TTSError(f"Failed to get voices: {str(e)}")

    def set_voice(self, voice_id: str):
        """
        Set the voice for TTS.

        Args:
            voice_id: Voice ID to use
        """
        try:
            with self._lock:
                self._engine.setProperty('voice', voice_id)
            logger.info(f"Voice set to: {voice_id}")
        except Exception as e:
            logger.error(f"Error setting voice: {e}")
            raise TTSError(f"Failed to set voice: {str(e)}")

    def set_speech_rate(self, rate: int):
        """
        Set speech rate (words per minute).

        Args:
            rate: Speech rate (typical range: 100-300)
        """
        try:
            with self._lock:
                self._engine.setProperty('rate', rate)
            logger.debug(f"Speech rate set to: {rate}")
        except Exception as e:
            logger.error(f"Error setting speech rate: {e}")
            raise TTSError(f"Failed to set speech rate: {str(e)}")

    def set_volume(self, volume: float):
        """
        Set volume level.

        Args:
            volume: Volume level (0.0 to 1.0)
        """
        try:
            volume = max(0.0, min(1.0, volume))  # Clamp to 0.0-1.0
            with self._lock:
                self._engine.setProperty('volume', volume)
            logger.debug(f"Volume set to: {volume}")
        except Exception as e:
            logger.error(f"Error setting volume: {e}")
            raise TTSError(f"Failed to set volume: {str(e)}")

    def text_to_speech_file(self, text: str, output_path: str):
        """
        Convert text to speech and save to file.

        Args:
            text: Text to convert
            output_path: Path to save audio file
        """
        try:
            with self._lock:
                self._engine.save_to_file(text, output_path)
                self._engine.runAndWait()
            logger.info(f"Audio saved to: {output_path}")
        except Exception as e:
            logger.error(f"Error generating speech file: {e}")
            raise TTSError(f"Failed to generate speech: {str(e)}")

    def chunk_text(self, text: str, chunk_size: int = 500) -> List[str]:
        """
        Chunk text into smaller pieces for streaming.

        Args:
            text: Full text content
            chunk_size: Approximate size of each chunk in characters

        Returns:
            List of text chunks
        """
        # Split by sentences for more natural chunking
        sentences = text.replace('!', '.').replace('?', '.').split('.')
        chunks = []
        current_chunk = []
        current_size = 0

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            sentence_size = len(sentence)

            if current_size + sentence_size > chunk_size and current_chunk:
                # Save current chunk
                chunks.append('. '.join(current_chunk) + '.')
                current_chunk = [sentence]
                current_size = sentence_size
            else:
                current_chunk.append(sentence)
                current_size += sentence_size

        # Add remaining chunk
        if current_chunk:
            chunks.append('. '.join(current_chunk) + '.')

        logger.debug(f"Text chunked into {len(chunks)} pieces")
        return chunks

    def apply_voice_settings(self, voice_id: Optional[str] = None,
                           speed: Optional[float] = None,
                           volume: Optional[float] = None):
        """
        Apply voice settings for customization.

        Args:
            voice_id: Voice ID (optional)
            speed: Speed multiplier (0.5-2.0, where 1.0 is default)
            volume: Volume level (0.0-1.0)
        """
        try:
            if voice_id:
                self.set_voice(voice_id)

            if speed is not None:
                # Convert speed multiplier to words per minute
                # Assume default rate is 200 WPM
                rate = int(settings.DEFAULT_SPEECH_RATE * speed)
                rate = max(100, min(300, rate))  # Clamp to reasonable range
                self.set_speech_rate(rate)

            if volume is not None:
                self.set_volume(volume)

            logger.info(f"Voice settings applied: voice={voice_id}, speed={speed}, volume={volume}")

        except Exception as e:
            logger.error(f"Error applying voice settings: {e}")
            raise TTSError(f"Failed to apply voice settings: {str(e)}")

    def text_to_speech_streaming(self, text_chunks: List[str]) -> Generator[str, None, None]:
        """
        Convert text chunks to speech files for streaming.
        Note: pyttsx3 doesn't support true real-time streaming,
        so we generate audio files per chunk.

        Args:
            text_chunks: List of text chunks

        Yields:
            Paths to generated audio files
        """
        import tempfile
        import os

        try:
            temp_dir = tempfile.gettempdir()

            for i, chunk in enumerate(text_chunks):
                # Generate unique filename
                audio_file = os.path.join(temp_dir, f"tts_chunk_{i}_{os.getpid()}.wav")

                # Generate speech
                self.text_to_speech_file(chunk, audio_file)

                yield audio_file

                # Clean up old file after a delay (caller should read it first)
                # In production, implement proper cleanup

        except Exception as e:
            logger.error(f"Error in streaming TTS: {e}")
            raise TTSError(f"Streaming TTS failed: {str(e)}")

    def cleanup(self):
        """Cleanup TTS engine resources"""
        try:
            if self._engine:
                with self._lock:
                    self._engine.stop()
                logger.info("TTS engine cleaned up")
        except Exception as e:
            logger.error(f"Error cleaning up TTS engine: {e}")


# Global TTS service instance
tts_service = TTSService()
