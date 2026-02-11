# app/utils/pdf_utils.py
import fitz  # PyMuPDF
import logging
from app.models.book import PDFType

logger = logging.getLogger(__name__)


def detect_pdf_type(pdf_path: str) -> PDFType:
    """
    Detect if PDF is text-based, scanned, or mixed.

    Args:
        pdf_path: Path to the PDF file

    Returns:
        PDFType enum value
    """
    try:
        doc = fitz.open(pdf_path)

        # Sample first 5 pages or all pages if fewer
        pages_to_check = min(5, len(doc))
        text_pages = 0
        empty_pages = 0

        for page_num in range(pages_to_check):
            page = doc[page_num]
            text = page.get_text().strip()

            # Check if page has significant text content
            if len(text) > 100:  # More than 100 characters
                text_pages += 1
            elif len(text) < 20:  # Very little text
                empty_pages += 1

        doc.close()

        # Determine PDF type based on text content
        if text_pages == pages_to_check:
            return PDFType.TEXT
        elif empty_pages == pages_to_check:
            return PDFType.SCANNED
        else:
            return PDFType.MIXED

    except Exception as e:
        logger.error(f"Error detecting PDF type: {e}")
        # Default to scanned if we can't determine
        return PDFType.SCANNED


def get_pdf_info(pdf_path: str) -> dict:
    """
    Extract basic information from PDF.

    Args:
        pdf_path: Path to the PDF file

    Returns:
        Dictionary with PDF metadata
    """
    try:
        doc = fitz.open(pdf_path)

        info = {
            "total_pages": len(doc),
            "title": doc.metadata.get("title", ""),
            "author": doc.metadata.get("author", ""),
            "subject": doc.metadata.get("subject", ""),
            "creator": doc.metadata.get("creator", ""),
        }

        doc.close()
        return info

    except Exception as e:
        logger.error(f"Error getting PDF info: {e}")
        return {
            "total_pages": 0,
            "title": "",
            "author": "",
            "subject": "",
            "creator": "",
        }
