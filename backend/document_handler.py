"""
Document Handler
Extracts text from uploaded PDF, DOCX, and TXT files.
"""

import os
import uuid
import logging
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)


class DocumentHandler:
    """Saves uploaded files and extracts their text content."""

    def __init__(self, upload_folder: str):
        self.upload_folder = upload_folder
        os.makedirs(upload_folder, exist_ok=True)

    def process_file(self, file) -> tuple:
        """
        Save *file* to disk and return (filename, extracted_text).
        Raises ValueError for unsupported formats.
        """
        original_name = secure_filename(file.filename)
        ext = original_name.rsplit('.', 1)[-1].lower()
        unique_name = f"{uuid.uuid4().hex}_{original_name}"
        save_path = os.path.join(self.upload_folder, unique_name)

        file.save(save_path)
        logger.info(f"Saved upload: {save_path}")

        try:
            if ext == 'pdf':
                text = self._extract_pdf(save_path)
            elif ext == 'docx':
                text = self._extract_docx(save_path)
            elif ext == 'txt':
                text = self._extract_txt(save_path)
            else:
                raise ValueError(f"Unsupported file type: .{ext}")
        finally:
            # Remove uploaded file after extraction to save disk space
            try:
                os.remove(save_path)
            except Exception:
                pass

        return original_name, text.strip()

    # ───────────────────────────── extractors ─────────────────────────────

    @staticmethod
    def _extract_pdf(path: str) -> str:
        try:
            import PyPDF2
            text_parts = []
            with open(path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
            return '\n'.join(text_parts)
        except ImportError:
            raise ImportError("PyPDF2 is not installed. Run: pip install PyPDF2")
        except Exception as e:
            raise RuntimeError(f"Failed to read PDF: {e}")

    @staticmethod
    def _extract_docx(path: str) -> str:
        try:
            from docx import Document
            doc = Document(path)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            return '\n'.join(paragraphs)
        except ImportError:
            raise ImportError("python-docx is not installed. Run: pip install python-docx")
        except Exception as e:
            raise RuntimeError(f"Failed to read DOCX: {e}")

    @staticmethod
    def _extract_txt(path: str) -> str:
        for encoding in ('utf-8', 'latin-1', 'cp1252'):
            try:
                with open(path, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        raise RuntimeError("Could not decode TXT file with common encodings.")
