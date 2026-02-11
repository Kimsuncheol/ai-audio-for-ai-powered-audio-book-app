# app/services/storage_service.py
import os
import shutil
import aiofiles
import logging
from pathlib import Path
from app.config import settings
from app.utils.exceptions import StorageError

logger = logging.getLogger(__name__)


class StorageService:
    """Service for managing file storage operations"""

    def __init__(self):
        self.pdf_path = settings.pdf_storage_path
        self.text_path = settings.text_storage_path
        self.cache_path = settings.cache_storage_path

        # Ensure directories exist
        self._ensure_directories()

    def _ensure_directories(self):
        """Ensure all storage directories exist"""
        for path in [self.pdf_path, self.text_path, self.cache_path]:
            Path(path).mkdir(parents=True, exist_ok=True)

    async def save_pdf(self, file_content: bytes, book_id: str, filename: str) -> str:
        """
        Save uploaded PDF file.

        Args:
            file_content: PDF file content as bytes
            book_id: Unique book identifier
            filename: Original filename

        Returns:
            Path to saved file
        """
        try:
            # Create filename with book_id
            ext = os.path.splitext(filename)[1]
            new_filename = f"{book_id}{ext}"
            file_path = os.path.join(self.pdf_path, new_filename)

            # Save file asynchronously
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(file_content)

            logger.info(f"PDF saved successfully: {file_path}")
            return file_path

        except Exception as e:
            logger.error(f"Error saving PDF: {e}")
            raise StorageError(f"Failed to save PDF: {str(e)}")

    async def save_text(self, text_content: str, book_id: str) -> str:
        """
        Save extracted text to file.

        Args:
            text_content: Extracted text content
            book_id: Unique book identifier

        Returns:
            Path to saved text file
        """
        try:
            filename = f"{book_id}.txt"
            file_path = os.path.join(self.text_path, filename)

            # Save text asynchronously
            async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
                await f.write(text_content)

            logger.info(f"Text saved successfully: {file_path}")
            return file_path

        except Exception as e:
            logger.error(f"Error saving text: {e}")
            raise StorageError(f"Failed to save text: {str(e)}")

    async def read_text(self, file_path: str) -> str:
        """
        Read text from file.

        Args:
            file_path: Path to text file

        Returns:
            Text content
        """
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                content = await f.read()
            return content

        except Exception as e:
            logger.error(f"Error reading text: {e}")
            raise StorageError(f"Failed to read text: {str(e)}")

    def delete_pdf(self, file_path: str) -> bool:
        """
        Delete PDF file.

        Args:
            file_path: Path to PDF file

        Returns:
            True if successful
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"PDF deleted: {file_path}")
                return True
            return False

        except Exception as e:
            logger.error(f"Error deleting PDF: {e}")
            raise StorageError(f"Failed to delete PDF: {str(e)}")

    def delete_text(self, file_path: str) -> bool:
        """
        Delete text file.

        Args:
            file_path: Path to text file

        Returns:
            True if successful
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Text file deleted: {file_path}")
                return True
            return False

        except Exception as e:
            logger.error(f"Error deleting text: {e}")
            raise StorageError(f"Failed to delete text: {str(e)}")

    def get_file_size(self, file_path: str) -> int:
        """
        Get file size in bytes.

        Args:
            file_path: Path to file

        Returns:
            File size in bytes
        """
        try:
            return os.path.getsize(file_path)
        except Exception as e:
            logger.error(f"Error getting file size: {e}")
            return 0


# Global storage service instance
storage_service = StorageService()
