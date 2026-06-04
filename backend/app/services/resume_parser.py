"""
Resume Parser â€” Extract text from PDF and DOCX files.
Lightweight, runs locally with minimal RAM.
"""
import io
import logging
from typing import Optional

logger = logging.getLogger(__name__)
from pdfminer.high_level import extract_text as pdf_extract_text
from pdfminer.layout import LAParams
from docx import Document


def parse_pdf(file_bytes: bytes) -> str:
    """
    Extract text from a PDF file using pdfminer.
    
    Args:
        file_bytes: Raw PDF file bytes
    
    Returns:
        Extracted text content
    """
    try:
        laparams = LAParams(
            line_margin=0.5,
            word_margin=0.1,
            char_margin=2.0,
            boxes_flow=0.5,
        )
        text = pdf_extract_text(
            io.BytesIO(file_bytes),
            laparams=laparams,
        )
        return clean_text(text)
    except Exception as e:
        print(f"[ERROR] PDF parsing error: {e}")
        return ""


def parse_docx(file_bytes: bytes) -> str:
    """
    Extract text from a DOCX file using python-docx.
    
    Args:
        file_bytes: Raw DOCX file bytes
    
    Returns:
        Extracted text content
    """
    try:
        doc = Document(io.BytesIO(file_bytes))
        paragraphs = []

        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text.strip())

        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text.strip())

        return clean_text("\n".join(paragraphs))
    except Exception as e:
        print(f"[ERROR] DOCX parsing error: {e}")
        return ""


def parse_resume(file_bytes: bytes, filename: str) -> str:
    """
    Parse a resume file based on its extension.
    
    Args:
        file_bytes: Raw file bytes
        filename: Original filename (used to detect format)
    
    Returns:
        Extracted text content
    """
    filename_lower = filename.lower()

    if filename_lower.endswith(".pdf"):
        return parse_pdf(file_bytes)
    elif filename_lower.endswith((".docx", ".doc")):
        return parse_docx(file_bytes)
    else:
        # Try as plain text
        try:
            return file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            return ""


def clean_text(text: str) -> str:
    """
    Clean and normalize extracted text.
    Removes excessive whitespace while preserving structure.
    """
    if not text:
        return ""

    lines = text.split("\n")
    cleaned_lines = []

    for line in lines:
        # Collapse multiple spaces into one
        cleaned = " ".join(line.split())
        if cleaned:
            cleaned_lines.append(cleaned)

    # Remove consecutive duplicate lines
    result = []
    prev = ""
    for line in cleaned_lines:
        if line != prev:
            result.append(line)
            prev = line

    return "\n".join(result)

