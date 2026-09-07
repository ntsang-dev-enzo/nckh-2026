import io
import base64
from pathlib import Path
from typing import Union
import pymupdf  # PyMuPDF
import pdfplumber
import docx

def decode_base64_content(base64_str: str) -> bytes:
    """Decodes raw base64 string or data-url base64 to bytes."""
    if not base64_str:
        return b""
    clean_str = base64_str.strip()
    if "," in clean_str and "base64" in clean_str:
        clean_str = clean_str.split(",", 1)[1]
    try:
        return base64.b64decode(clean_str)
    except Exception as e:
        print(f"[DocParser] Error decoding base64: {e}")
        return b""

def extract_text_from_pdf(file_bytes_or_path: Union[bytes, str, Path]) -> str:
    """
    Extracts text from PDF using PyMuPDF (fitz).
    If text is sparse or empty, attempts extraction with pdfplumber.
    """
    text = ""
    try:
        # 1. Primary extraction with PyMuPDF
        if isinstance(file_bytes_or_path, (str, Path)):
            doc = pymupdf.open(str(file_bytes_or_path))
        else:
            doc = pymupdf.open(stream=file_bytes_or_path, filetype="pdf")
        
        pages_text = []
        for page in doc:
            p_txt = page.get_text()
            if p_txt:
                pages_text.append(p_txt)
        doc.close()
        text = "\n".join(pages_text).strip()
    except Exception as e:
        print(f"[DocParser] PyMuPDF extraction warning: {e}")

    # 2. Fallback / enhancement with pdfplumber if PyMuPDF returned little or no text
    if len(text) < 50:
        try:
            stream = io.BytesIO(file_bytes_or_path) if isinstance(file_bytes_or_path, bytes) else open(file_bytes_or_path, "rb")
            with pdfplumber.open(stream) as pdf:
                plumber_pages = [page.extract_text() or "" for page in pdf.pages]
                plumber_text = "\n".join(plumber_pages).strip()
                if len(plumber_text) > len(text):
                    text = plumber_text
            if not isinstance(file_bytes_or_path, bytes):
                stream.close()
        except Exception as e:
            print(f"[DocParser] pdfplumber fallback warning: {e}")

    return text

def extract_text_from_docx(file_bytes_or_path: Union[bytes, str, Path]) -> str:
    """Extracts text from Word .docx file using python-docx."""
    try:
        if isinstance(file_bytes_or_path, bytes):
            stream = io.BytesIO(file_bytes_or_path)
            doc = docx.Document(stream)
        else:
            doc = docx.Document(str(file_bytes_or_path))
        
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        # Also extract table text
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text.strip())
        return "\n".join(paragraphs).strip()
    except Exception as e:
        print(f"[DocParser] python-docx extraction warning: {e}")
        return ""

def extract_text_from_upload(file_name: str, raw_content: Union[bytes, str]) -> str:
    """
    Universal text extractor handling PDF, Word (.docx), TXT, MD, CSV,
    accepting either bytes or base64 string.
    """
    ext = Path(file_name).suffix.lower().lstrip(".")
    
    # Convert base64 to bytes if string
    if isinstance(raw_content, str):
        if raw_content.startswith("data:") or len(raw_content) > 100:
            file_bytes = decode_base64_content(raw_content)
        else:
            file_bytes = raw_content.encode("utf-8")
    else:
        file_bytes = raw_content

    if not file_bytes:
        return ""

    if ext == "pdf":
        return extract_text_from_pdf(file_bytes)
    elif ext in ["docx", "doc"]:
        return extract_text_from_docx(file_bytes)
    elif ext in ["txt", "md", "csv", "json", "log", "sql"]:
        try:
            return file_bytes.decode("utf-8", errors="ignore").strip()
        except Exception:
            return ""
    else:
        # Best effort UTF-8 decode
        try:
            return file_bytes.decode("utf-8", errors="ignore").strip()
        except Exception:
            return ""
