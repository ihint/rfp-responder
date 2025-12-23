"""
Document parsing service for PDF and DOCX files.
Extracts text and chunks it for vector storage.
"""
import fitz  # PyMuPDF
from docx import Document
from pathlib import Path
from typing import Generator
import re


class DocumentParser:
    """Parse PDF and DOCX documents into text chunks."""

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def parse_file(self, file_path: Path) -> list[dict]:
        """Parse a document and return chunks with metadata."""
        suffix = file_path.suffix.lower()

        if suffix == ".pdf":
            text = self._parse_pdf(file_path)
        elif suffix in [".docx", ".doc"]:
            text = self._parse_docx(file_path)
        else:
            raise ValueError(f"Unsupported file type: {suffix}")

        chunks = self._chunk_text(text)
        return [
            {
                "text": chunk,
                "source": file_path.name,
                "chunk_index": i
            }
            for i, chunk in enumerate(chunks)
        ]

    def _parse_pdf(self, file_path: Path) -> str:
        """Extract text from PDF."""
        doc = fitz.open(file_path)
        text_parts = []

        for page_num, page in enumerate(doc):
            text = page.get_text()
            if text.strip():
                text_parts.append(f"[Page {page_num + 1}]\n{text}")

        doc.close()
        return "\n\n".join(text_parts)

    def _parse_docx(self, file_path: Path) -> str:
        """Extract text from DOCX."""
        doc = Document(file_path)
        text_parts = []

        for para in doc.paragraphs:
            if para.text.strip():
                # Preserve heading structure
                if para.style.name.startswith("Heading"):
                    text_parts.append(f"\n## {para.text}\n")
                else:
                    text_parts.append(para.text)

        # Also get text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells)
                if row_text.strip():
                    text_parts.append(row_text)

        return "\n".join(text_parts)

    def _chunk_text(self, text: str) -> list[str]:
        """Split text into overlapping chunks."""
        # Clean up whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' +', ' ', text)

        chunks = []
        start = 0

        while start < len(text):
            end = start + self.chunk_size

            # Try to break at paragraph or sentence boundary
            if end < len(text):
                # Look for paragraph break
                para_break = text.rfind('\n\n', start, end)
                if para_break > start + self.chunk_size // 2:
                    end = para_break
                else:
                    # Look for sentence break
                    sentence_break = text.rfind('. ', start, end)
                    if sentence_break > start + self.chunk_size // 2:
                        end = sentence_break + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - self.chunk_overlap

        return chunks


# Singleton instance
parser = DocumentParser()
