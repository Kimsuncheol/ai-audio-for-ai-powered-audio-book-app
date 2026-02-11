# app/services/ocr_service.py
import ocrmypdf
import logging
import os
import tempfile
from app.utils.exceptions import OCRError

logger = logging.getLogger(__name__)


class OCRService:
    """Service for OCR processing of scanned PDFs"""

    def process_scanned_pdf(self, input_pdf_path: str) -> str:
        """
        Process scanned PDF with OCR to make it searchable.

        Args:
            input_pdf_path: Path to input PDF file

        Returns:
            Path to OCR-processed PDF file
        """
        try:
            # Create output file path in temp directory
            temp_dir = tempfile.gettempdir()
            filename = os.path.basename(input_pdf_path)
            name, ext = os.path.splitext(filename)
            output_path = os.path.join(temp_dir, f"{name}_ocr{ext}")

            logger.info(f"Starting OCR processing for: {input_pdf_path}")

            # Run OCRmyPDF
            ocrmypdf.ocr(
                input_pdf_path,
                output_path,
                deskew=True,
                skip_text=True,  # Skip pages that already have text
                optimize=1,  # Light optimization
                progress_bar=False,
                language='eng',  # Default to English, can be configurable
            )

            logger.info(f"OCR processing completed: {output_path}")
            return output_path

        except ocrmypdf.exceptions.PriorOcrFoundError:
            logger.warning("PDF already contains text, skipping OCR")
            return input_pdf_path

        except ocrmypdf.exceptions.EncryptedPdfError:
            logger.error("PDF is encrypted, cannot process")
            raise OCRError("PDF is encrypted and cannot be processed")

        except Exception as e:
            logger.error(f"Error during OCR processing: {e}")
            raise OCRError(f"OCR processing failed: {str(e)}")

    def process_page_by_page(self, input_pdf_path: str, max_pages: int = None) -> str:
        """
        Process scanned PDF page by page (useful for large files).

        Args:
            input_pdf_path: Path to input PDF file
            max_pages: Maximum number of pages to process (None for all)

        Returns:
            Path to OCR-processed PDF file
        """
        try:
            temp_dir = tempfile.gettempdir()
            filename = os.path.basename(input_pdf_path)
            name, ext = os.path.splitext(filename)
            output_path = os.path.join(temp_dir, f"{name}_ocr{ext}")

            logger.info(f"Starting page-by-page OCR for: {input_pdf_path}")

            # OCRmyPDF options for page-by-page processing
            ocrmypdf.ocr(
                input_pdf_path,
                output_path,
                deskew=True,
                skip_text=True,
                optimize=1,
                progress_bar=False,
                language='eng',
                pages=f"1-{max_pages}" if max_pages else None,
                # Use less memory by processing pages individually
                use_threads=True,
            )

            logger.info(f"Page-by-page OCR completed: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error during page-by-page OCR: {e}")
            raise OCRError(f"OCR processing failed: {str(e)}")


# Global OCR service instance
ocr_service = OCRService()
