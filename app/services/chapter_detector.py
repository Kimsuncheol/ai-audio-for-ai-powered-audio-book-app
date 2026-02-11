# app/services/chapter_detector.py
import re
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class ChapterDetector:
    """Service for detecting chapters in text content"""

    # Common chapter patterns
    CHAPTER_PATTERNS = [
        r'^Chapter\s+(\d+|[IVXLCDM]+)\b',  # Chapter 1, Chapter I
        r'^CHAPTER\s+(\d+|[IVXLCDM]+)\b',  # CHAPTER 1, CHAPTER I
        r'^Ch\.\s+(\d+)',  # Ch. 1
        r'^Part\s+(\d+|[IVXLCDM]+)\b',  # Part 1, Part I
        r'^PART\s+(\d+|[IVXLCDM]+)\b',  # PART 1, PART I
        r'^Section\s+(\d+)',  # Section 1
        r'^\d+\.\s+[A-Z]',  # 1. Title (numbered sections)
    ]

    def detect_chapters(self, text: str, pages_text: List[str] = None) -> List[Dict[str, Any]]:
        """
        Detect chapters in text content using pattern matching.

        Args:
            text: Full text content
            pages_text: Optional list of text per page

        Returns:
            List of chapter dictionaries with metadata
        """
        chapters = []
        lines = text.split('\n')

        chapter_num = 0
        for i, line in enumerate(lines):
            line_stripped = line.strip()

            # Check each pattern
            for pattern in self.CHAPTER_PATTERNS:
                match = re.match(pattern, line_stripped, re.IGNORECASE)
                if match:
                    chapter_num += 1

                    # Calculate character position
                    start_position = text.find(line)

                    # Try to extract chapter title (next non-empty line)
                    title = self._extract_chapter_title(lines, i)

                    chapter = {
                        "number": chapter_num,
                        "title": title or f"Chapter {chapter_num}",
                        "start_position": start_position,
                        "end_position": None,  # Will be set when next chapter found
                        "start_page": self._estimate_page(pages_text, start_position) if pages_text else None,
                        "end_page": None,
                    }

                    # Set end position of previous chapter
                    if chapters:
                        chapters[-1]["end_position"] = start_position
                        if pages_text:
                            chapters[-1]["end_page"] = chapter["start_page"] - 1 if chapter["start_page"] else None

                    chapters.append(chapter)
                    logger.debug(f"Detected chapter: {title}")
                    break

        # Set end position of last chapter
        if chapters:
            chapters[-1]["end_position"] = len(text)
            if pages_text:
                chapters[-1]["end_page"] = len(pages_text)

        logger.info(f"Detected {len(chapters)} chapters")
        return chapters

    def _extract_chapter_title(self, lines: List[str], start_index: int, max_lines: int = 3) -> str:
        """
        Extract chapter title from subsequent lines.

        Args:
            lines: All lines of text
            start_index: Index of chapter marker line
            max_lines: Maximum lines to check for title

        Returns:
            Extracted title or empty string
        """
        title_parts = []

        # Check if the chapter marker line itself contains a title
        first_line = lines[start_index].strip()
        # Remove common chapter prefixes
        for pattern in self.CHAPTER_PATTERNS:
            first_line = re.sub(pattern, '', first_line, flags=re.IGNORECASE).strip()

        if first_line and len(first_line) > 2:
            title_parts.append(first_line)

        # Check next few lines for title
        for i in range(1, max_lines + 1):
            if start_index + i >= len(lines):
                break

            line = lines[start_index + i].strip()

            # Skip empty lines
            if not line:
                continue

            # Stop if line looks like paragraph text (too long or starts with lowercase)
            if len(line) > 100 or (line and line[0].islower()):
                break

            title_parts.append(line)

        # Combine title parts
        title = ' '.join(title_parts)

        # Clean up title
        title = title.strip(':-_.,')

        return title[:200]  # Limit title length

    def _estimate_page(self, pages_text: List[str], char_position: int) -> int:
        """
        Estimate page number based on character position.

        Args:
            pages_text: List of text per page
            char_position: Character position in full text

        Returns:
            Estimated page number (1-indexed)
        """
        if not pages_text:
            return None

        current_pos = 0
        for page_num, page_text in enumerate(pages_text, start=1):
            current_pos += len(page_text) + 2  # +2 for newlines between pages

            if current_pos >= char_position:
                return page_num

        return len(pages_text)

    def create_fallback_chapters(self, text: str, chunk_size: int = 10000) -> List[Dict[str, Any]]:
        """
        Create fallback chapters by splitting text into equal chunks
        (used when pattern-based detection fails).

        Args:
            text: Full text content
            chunk_size: Approximate characters per chapter

        Returns:
            List of chapter dictionaries
        """
        chapters = []
        text_length = len(text)
        num_chapters = max(1, text_length // chunk_size)

        for i in range(num_chapters):
            start_pos = i * chunk_size
            end_pos = min((i + 1) * chunk_size, text_length)

            chapter = {
                "number": i + 1,
                "title": f"Section {i + 1}",
                "start_position": start_pos,
                "end_position": end_pos,
                "start_page": None,
                "end_page": None,
            }
            chapters.append(chapter)

        logger.info(f"Created {len(chapters)} fallback chapters")
        return chapters


# Global chapter detector instance
chapter_detector = ChapterDetector()
