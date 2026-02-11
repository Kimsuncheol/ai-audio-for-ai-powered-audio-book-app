# app/utils/exceptions.py

class PDFProcessingError(Exception):
    """Raised when PDF processing fails"""
    pass


class OCRError(Exception):
    """Raised when OCR processing fails"""
    pass


class TTSError(Exception):
    """Raised when TTS generation fails"""
    pass


class InvalidBookError(Exception):
    """Raised when book is invalid or not found"""
    pass


class StorageError(Exception):
    """Raised when storage operations fail"""
    pass


class ChapterDetectionError(Exception):
    """Raised when chapter detection fails"""
    pass
