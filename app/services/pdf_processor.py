# app/services/pdf_processor.py
import logging
import os
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.book import Book, PDFType, ProcessingStatus
from app.utils.pdf_utils import detect_pdf_type, get_pdf_info
from app.utils.exceptions import PDFProcessingError
from app.services.storage_service import storage_service
from app.services.text_extractor import text_extractor
from app.services.ocr_service import ocr_service
from app.services.chapter_detector import chapter_detector

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Main service for orchestrating PDF processing pipeline"""

    async def process_pdf(self, book_id: str, db: AsyncSession):
        """
        Process PDF file: detect type, extract text, detect chapters.

        Args:
            book_id: Book ID to process
            db: Database session
        """
        try:
            # Get book from database
            result = await db.execute(select(Book).where(Book.id == book_id))
            book = result.scalar_one_or_none()

            if not book:
                raise PDFProcessingError(f"Book {book_id} not found")

            # Update status to processing
            book.processing_status = ProcessingStatus.PROCESSING
            await db.commit()

            logger.info(f"Starting PDF processing for book {book_id}")

            # Step 1: Detect PDF type
            pdf_type = detect_pdf_type(book.file_path)
            book.pdf_type = pdf_type
            logger.info(f"PDF type detected: {pdf_type}")

            # Step 2: Get PDF metadata
            pdf_info = get_pdf_info(book.file_path)
            book.total_pages = pdf_info["total_pages"]

            # Update title if not set and available in metadata
            if not book.title or book.title == book.filename:
                if pdf_info["title"]:
                    book.title = pdf_info["title"]

            await db.commit()

            # Step 3: Extract or OCR text
            text_content = None
            pages_text = None

            if pdf_type == PDFType.SCANNED or pdf_type == PDFType.MIXED:
                # Process with OCR
                logger.info("Processing scanned PDF with OCR...")
                ocr_pdf_path = ocr_service.process_scanned_pdf(book.file_path)

                # Extract text from OCR-processed PDF
                text_content = text_extractor.extract_text(ocr_pdf_path)
                pages_text = text_extractor.extract_text_by_page(ocr_pdf_path)

                # Clean up temp OCR file if different from original
                if ocr_pdf_path != book.file_path and os.path.exists(ocr_pdf_path):
                    os.remove(ocr_pdf_path)

            else:
                # Extract text directly
                logger.info("Extracting text from PDF...")
                text_content = text_extractor.extract_text(book.file_path)
                pages_text = text_extractor.extract_text_by_page(book.file_path)

            # Clean text
            text_content = text_extractor.clean_text(text_content)

            # Step 4: Store text
            book.total_characters = len(text_content)

            # Store in DB for small books, file for large books
            if len(text_content) < 500000:  # < 500KB
                book.text_content = text_content
                book.text_file_path = None
            else:
                # Save to file
                text_file_path = await storage_service.save_text(text_content, book_id)
                book.text_content = None
                book.text_file_path = text_file_path

            logger.info(f"Text extracted: {book.total_characters} characters")

            # Step 5: Detect chapters
            logger.info("Detecting chapters...")
            chapters = chapter_detector.detect_chapters(text_content, pages_text)

            # If no chapters detected, create fallback chapters
            if not chapters:
                logger.warning("No chapters detected, creating fallback chapters")
                chapters = chapter_detector.create_fallback_chapters(text_content)

            book.chapters = chapters
            logger.info(f"Detected {len(chapters)} chapters")

            # Step 6: Update status to completed
            book.processing_status = ProcessingStatus.COMPLETED
            book.error_message = None
            await db.commit()

            logger.info(f"PDF processing completed successfully for book {book_id}")

        except Exception as e:
            logger.error(f"Error processing PDF {book_id}: {e}")

            # Update book status to failed
            try:
                result = await db.execute(select(Book).where(Book.id == book_id))
                book = result.scalar_one_or_none()
                if book:
                    book.processing_status = ProcessingStatus.FAILED
                    book.error_message = str(e)
                    await db.commit()
            except Exception as db_error:
                logger.error(f"Error updating book status: {db_error}")

            raise PDFProcessingError(f"PDF processing failed: {str(e)}")

    async def get_book_text(self, book: Book) -> str:
        """
        Get full text content for a book.

        Args:
            book: Book model instance

        Returns:
            Full text content
        """
        try:
            if book.text_content:
                return book.text_content
            elif book.text_file_path:
                return await storage_service.read_text(book.text_file_path)
            else:
                raise PDFProcessingError("No text content available for this book")

        except Exception as e:
            logger.error(f"Error getting book text: {e}")
            raise PDFProcessingError(f"Failed to get book text: {str(e)}")

    async def get_chapter_text(self, book: Book, chapter_number: int) -> str:
        """
        Get text for a specific chapter.

        Args:
            book: Book model instance
            chapter_number: Chapter number (1-indexed)

        Returns:
            Chapter text content
        """
        try:
            full_text = await self.get_book_text(book)

            if not book.chapters:
                raise PDFProcessingError("No chapters available for this book")

            # Find chapter
            chapter = None
            for ch in book.chapters:
                if ch["number"] == chapter_number:
                    chapter = ch
                    break

            if not chapter:
                raise PDFProcessingError(f"Chapter {chapter_number} not found")

            # Extract chapter text
            start = chapter["start_position"]
            end = chapter["end_position"]
            chapter_text = full_text[start:end]

            return chapter_text

        except Exception as e:
            logger.error(f"Error getting chapter text: {e}")
            raise PDFProcessingError(f"Failed to get chapter text: {str(e)}")


# Global PDF processor instance
pdf_processor = PDFProcessor()
