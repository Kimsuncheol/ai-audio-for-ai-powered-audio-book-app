# app/services/text_extractor.py
import fitz  # PyMuPDF
import logging
from app.utils.exceptions import PDFProcessingError

logger = logging.getLogger(__name__)


class TextExtractor:
    """Service for extracting text from PDFs using PyMuPDF"""

    def extract_text(self, pdf_path: str) -> str:
        """
        Extract text from PDF file.

        Args:
            pdf_path: Path to PDF file

        Returns:
            Extracted text content
        """
        try:
            doc = fitz.open(pdf_path)
            text_content = []

            logger.info(f"Extracting text from {len(doc)} pages")

            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                text_content.append(text)

            doc.close()

            full_text = "\n\n".join(text_content)
            logger.info(f"Extracted {len(full_text)} characters")

            return full_text

        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise PDFProcessingError(f"Failed to extract text: {str(e)}")

    def extract_text_by_page(self, pdf_path: str) -> list[str]:
        """
        Extract text from PDF, returning list of pages.

        Args:
            pdf_path: Path to PDF file

        Returns:
            List of text content per page
        """
        try:
            doc = fitz.open(pdf_path)
            pages = []

            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                pages.append(text)

            doc.close()

            logger.info(f"Extracted text from {len(pages)} pages")
            return pages

        except Exception as e:
            logger.error(f"Error extracting text by page: {e}")
            raise PDFProcessingError(f"Failed to extract text: {str(e)}")

    def clean_text(self, text: str) -> str:
        """
        Clean extracted text (remove excessive whitespace, fix encoding issues).

        Args:
            text: Raw extracted text

        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        lines = text.split('\n')
        cleaned_lines = [line.strip() for line in lines if line.strip()]

        # Join with single newlines
        cleaned_text = '\n'.join(cleaned_lines)

        # Remove excessive spaces
        import re
        cleaned_text = re.sub(r' +', ' ', cleaned_text)

        return cleaned_text


# Global text extractor instance
text_extractor = TextExtractor()
