"""Read the text of an uploaded .txt or .pdf notice. The file itself is not kept."""

import io
import re

from pypdf import PdfReader

MAX_BYTES = 2 * 1024 * 1024
MAX_PAGES = 20
MAX_TEXT = 20_000


class BadDocument(ValueError):
    """The message is safe to show to the user."""


def tidy(text: str) -> str:
    """PDF lines break in the middle of sentences. Keep blank lines, join the rest."""
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = (" ".join(part.split()) for part in re.split(r"\n\s*\n", text))
    return "\n\n".join(part for part in paragraphs if part)


def _pdf_text(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise BadDocument("The PDF is locked with a password")
        if len(reader.pages) > MAX_PAGES:
            raise BadDocument(f"The PDF has more than {MAX_PAGES} pages")
        return "\n\n".join(page.extract_text() for page in reader.pages)
    except BadDocument:
        raise
    except Exception as error:  # a broken file can fail in many ways inside the parser
        raise BadDocument("The PDF could not be read") from error


def read_document(name: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise BadDocument("The file is larger than 2 MB")
    if name.lower().endswith(".pdf"):
        if not data.startswith(b"%PDF-"):
            raise BadDocument("This is not a PDF file")
        text = _pdf_text(data)
    elif name.lower().endswith(".txt"):
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise BadDocument("The text file is not UTF-8") from error
    else:
        raise BadDocument("Only .txt and .pdf files are accepted")
    text = tidy(text)
    if not text:
        raise BadDocument("No text found. A scanned PDF has pictures of text, which we cannot read")
    if len(text) > MAX_TEXT:
        raise BadDocument(f"The notice is longer than {MAX_TEXT} characters")
    return text
