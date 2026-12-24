"""Bounded ingestion of text sources. Page numbers are physical, one-based."""
import re
import unicodedata
from enum import StrEnum
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader
from pydantic import Field

from .models import Strict

MAX_BYTES = 5 * 1024 * 1024
MAX_TEXT = 80000


class FailureKind(StrEnum):
    RATE = "rate_limit"
    UNAVAILABLE = "service_unavailable"
    TIMEOUT = "provider_timeout"
    DEADLINE = "operation_deadline"
    OUTPUT = "invalid_structured_output"
    SCHEMA = "schema_validation"
    EVIDENCE = "evidence_verification"
    SEMANTIC = "semantic_rejection"
    IRRELEVANT = "semantic_rejection.irrelevant"
    UNSUPPORTED = "semantic_rejection.unsupported_rule"
    MISCONCEPTION = "semantic_rejection.unrecognized_misconception"
    CONFIG = "configuration"
    UNKNOWN = "unknown_upstream"


class Problem(Exception):
    def __init__(self, status, detail, *, code=None, kind: FailureKind | None = None):
        self.kind = kind
        self.axis = None
        self.code = code or {409: "invalid_transition", 404: "missing_session",
                             429: "provider_failure", 502: "provider_failure"}.get(status, "unavailable")
        self.status, self.detail = status, detail


class Paste(Strict):
    title: str = Field(min_length=1, max_length=120)
    text: str = Field(min_length=1, max_length=MAX_TEXT)


class Page(Strict):
    page: int
    page_id: str
    excerpt_id: str
    text: str


class Document(Strict):
    id: str
    title: str
    origin: str
    pages: tuple[Page, ...]


def digest(value: bytes):
    return sha256(value).hexdigest()


def normalize(text):
    lines = unicodedata.normalize("NFC", text).splitlines()
    return "\n".join(line.rstrip() for line in lines if line.strip()).strip()


def make_document(title, origin, texts, raw):
    identifier = digest(raw)
    pages = []
    total = 0
    for index, value in enumerate(texts, 1):
        text = normalize(value)
        total += len(text)
        if total > MAX_TEXT:
            raise Problem(413, "Extracted material exceeds 80000 characters")
        if not text:
            raise Problem(422, f"Empty or scanned page {index}. Paste readable text.")
        if ("\ufffd" in text or "\x00" in text or len(text) < 60
                or sum(c.isalpha() for c in text) < 25 or len(set(text.casefold())) < 12):
            raise Problem(422, f"Inadequate text on page {index}. Check extraction.")
        pid = f"{identifier}:p{index}"
        pages.append(Page(page=index, page_id=pid,
                          excerpt_id=f"{pid}:{digest(text.encode())[:16]}", text=text))
    if not pages or not title.strip():
        raise Problem(422, "Provide a title and readable material")
    return Document(id=identifier, title=title.strip(), origin=origin, pages=tuple(pages))


def paste(data: Paste):
    text = normalize(data.text)
    return make_document(data.title, "pasted", [text], text.encode())


def pdf(raw: bytes):
    if len(raw) > MAX_BYTES:
        raise Problem(413, "PDF exceeds 5 MiB")
    if not raw.startswith(b"%PDF-"):
        raise Problem(415, "Expected a PDF file")
    try:
        reader = PdfReader(BytesIO(raw), strict=True)
        if reader.is_encrypted or not 1 <= len(reader.pages) <= 30:
            raise Problem(422, "Use an unencrypted PDF with 1–30 pages")
        return make_document("Uploaded PDF", "pdf",
                             (page.extract_text() for page in reader.pages), raw)
    except Problem:
        raise
    except Exception:
        raise Problem(422, "Unreadable PDF. Paste the source text instead.") from None


_INVALID_UNICODE_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ufffd]")


def has_invalid_unicode(text: str) -> bool:
    """Detect C0/C1 control characters (excluding tab/CR/LF) or U+FFFD replacement chars."""
    return bool(_INVALID_UNICODE_RE.search(text))


# Conservative triage for obvious instruction overrides. Never a semantic guarantee.
def suspicious(text):
    return bool(re.search(
        r"ignore\s+(?:all |the )?(?:previous|prior|above|system|instructions|rules)|"
        r"system\s*(?:prompt|:)|override\s+(?:rules|instructions)|"
        r"return\s+(?:correct|understanding_demonstrated)|निर्देशों को अनदेखा",
        unicodedata.normalize("NFKC", text), re.I))
