import io
import logging
from pptx import Presentation

logger = logging.getLogger(__name__)


class DeckParser:
    """Extract text content from a PowerPoint (.pptx) file."""

    def parse(self, file_bytes: bytes) -> str:
        """
        Parse a .pptx file and return a structured text representation.
        Each slide is separated by a header line.
        """
        try:
            prs = Presentation(io.BytesIO(file_bytes))
        except Exception:
            logger.exception("Failed to parse PPTX")
            return "[Error: could not parse this PowerPoint file]"

        parts: list[str] = []
        for idx, slide in enumerate(prs.slides, start=1):
            slide_texts: list[str] = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        text = paragraph.text.strip()
                        if text:
                            slide_texts.append(text)

                # Also grab text from tables
                if shape.has_table:
                    for row in shape.table.rows:
                        row_text = " | ".join(
                            cell.text.strip() for cell in row.cells if cell.text.strip()
                        )
                        if row_text:
                            slide_texts.append(row_text)

            parts.append(f"--- Slide {idx} ---\n" + "\n".join(slide_texts))

        return "\n\n".join(parts)
