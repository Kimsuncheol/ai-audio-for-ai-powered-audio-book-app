# app/api/books.py
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import List
import uuid
import logging
from app.database import get_db
from app.models.book import Book, ProcessingStatus
from app.models.schemas import (
    BookResponse,
    BookListResponse,
    BookTextResponse,
    BookStatusResponse,
    ErrorResponse
)
from app.services.storage_service import storage_service
from app.services.pdf_processor import pdf_processor
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/books/upload", response_model=BookResponse, status_code=201)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload a PDF file and start processing in the background.

    - **file**: PDF file to upload
    """
    try:
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are allowed")

        # Read file content
        file_content = await file.read()
        file_size = len(file_content)

        # Validate file size
        if file_size > settings.max_file_size_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size: {settings.MAX_FILE_SIZE_MB}MB"
            )

        if file_size == 0:
            raise HTTPException(status_code=400, detail="File is empty")

        # Generate book ID
        book_id = str(uuid.uuid4())

        # Save PDF file
        file_path = await storage_service.save_pdf(file_content, book_id, file.filename)

        # Create book record
        book = Book(
            id=book_id,
            title=file.filename,  # Will be updated during processing
            filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            processing_status=ProcessingStatus.PENDING
        )

        db.add(book)
        await db.commit()
        await db.refresh(book)

        # Start background processing
        background_tasks.add_task(pdf_processor.process_pdf, book_id, db)

        logger.info(f"PDF uploaded successfully: {book_id}")

        return book

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading PDF: {e}")
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")


@router.get("/books", response_model=BookListResponse)
async def list_books(db: AsyncSession = Depends(get_db)):
    """
    Get list of all books.
    """
    try:
        result = await db.execute(select(Book).order_by(Book.upload_date.desc()))
        books = result.scalars().all()

        return BookListResponse(
            books=[BookResponse.model_validate(book) for book in books],
            total=len(books)
        )

    except Exception as e:
        logger.error(f"Error listing books: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving books: {str(e)}")


@router.get("/books/{book_id}", response_model=BookResponse)
async def get_book(book_id: str, db: AsyncSession = Depends(get_db)):
    """
    Get detailed information about a specific book.

    - **book_id**: Book ID
    """
    try:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one_or_none()

        if not book:
            raise HTTPException(status_code=404, detail="Book not found")

        # Update last_accessed
        from sqlalchemy.sql import func
        book.last_accessed = func.now()
        await db.commit()

        return book

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting book: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving book: {str(e)}")


@router.get("/books/{book_id}/text", response_model=BookTextResponse)
async def get_book_text(book_id: str, db: AsyncSession = Depends(get_db)):
    """
    Get extracted text content for a book.

    - **book_id**: Book ID
    """
    try:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one_or_none()

        if not book:
            raise HTTPException(status_code=404, detail="Book not found")

        if book.processing_status != ProcessingStatus.COMPLETED:
            raise HTTPException(
                status_code=400,
                detail=f"Book is not ready. Status: {book.processing_status.value}"
            )

        # Get text content
        text_content = await pdf_processor.get_book_text(book)

        return BookTextResponse(
            book_id=book.id,
            title=book.title,
            text=text_content,
            total_characters=book.total_characters or len(text_content)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting book text: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving text: {str(e)}")


@router.get("/books/{book_id}/chapters")
async def get_book_chapters(book_id: str, db: AsyncSession = Depends(get_db)):
    """
    Get chapters for a book.

    - **book_id**: Book ID
    """
    try:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one_or_none()

        if not book:
            raise HTTPException(status_code=404, detail="Book not found")

        if book.processing_status != ProcessingStatus.COMPLETED:
            raise HTTPException(
                status_code=400,
                detail=f"Book is not ready. Status: {book.processing_status.value}"
            )

        return {
            "book_id": book.id,
            "title": book.title,
            "chapters": book.chapters or [],
            "total_chapters": len(book.chapters) if book.chapters else 0
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chapters: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving chapters: {str(e)}")


@router.get("/books/{book_id}/status", response_model=BookStatusResponse)
async def get_book_status(book_id: str, db: AsyncSession = Depends(get_db)):
    """
    Get processing status for a book.

    - **book_id**: Book ID
    """
    try:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one_or_none()

        if not book:
            raise HTTPException(status_code=404, detail="Book not found")

        # Calculate progress (simplified)
        progress = None
        if book.processing_status == ProcessingStatus.PENDING:
            progress = 0.0
        elif book.processing_status == ProcessingStatus.PROCESSING:
            progress = 50.0
        elif book.processing_status == ProcessingStatus.COMPLETED:
            progress = 100.0
        elif book.processing_status == ProcessingStatus.FAILED:
            progress = 0.0

        return BookStatusResponse(
            book_id=book.id,
            status=book.processing_status,
            error_message=book.error_message,
            progress_percent=progress
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting status: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving status: {str(e)}")


@router.delete("/books/{book_id}", status_code=204)
async def delete_book(book_id: str, db: AsyncSession = Depends(get_db)):
    """
    Delete a book and its associated files.

    - **book_id**: Book ID
    """
    try:
        result = await db.execute(select(Book).where(Book.id == book_id))
        book = result.scalar_one_or_none()

        if not book:
            raise HTTPException(status_code=404, detail="Book not found")

        # Delete files
        try:
            storage_service.delete_pdf(book.file_path)
            if book.text_file_path:
                storage_service.delete_text(book.text_file_path)
        except Exception as e:
            logger.warning(f"Error deleting files: {e}")

        # Delete from database
        await db.execute(delete(Book).where(Book.id == book_id))
        await db.commit()

        logger.info(f"Book deleted: {book_id}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting book: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting book: {str(e)}")
