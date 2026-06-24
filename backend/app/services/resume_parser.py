"""Résumé parsing: file bytes → raw text → structured draft.

Text extraction is deterministic (pdfplumber / python-docx / utf-8). Turning raw
text into a structured profile draft uses the LLM when available; offline, a
heuristic sectioniser produces a usable draft so the flow works without keys.
Everything produced here is `unconfirmed` until the user verifies it (ADR-0007).
"""

from __future__ import annotations

import io
import re
from typing import Any

from app.core.logging import get_logger

log = get_logger("services.resume_parser")

SUPPORTED_MIME = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "text/plain": "txt",
}
MAX_BYTES = 10 * 1024 * 1024  # 10 MB

_EMAIL_RE = re.compile(r"[\w.\-+]+@[\w\-]+\.[\w.\-]+")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-()]{7,}\d)")
_LINK_RE = re.compile(r"(https?://[^\s)]+|(?:www\.)?(?:linkedin\.com|github\.com)/[^\s)]+)", re.I)

_SECTION_HEADINGS = {
    "experience": ["experience", "employment", "work history", "professional experience"],
    "education": ["education", "academic"],
    "skills": ["skills", "technical skills", "competencies"],
    "projects": ["projects", "personal projects"],
    "certifications": ["certifications", "certificates", "licenses"],
    "volunteering": ["volunteering", "volunteer"],
    "research": ["research", "publications"],
    "extracurricular": ["extracurricular", "activities", "interests"],
}


def extract_text(data: bytes, mime_type: str) -> str:
    kind = SUPPORTED_MIME.get(mime_type)
    if kind == "pdf":
        import pdfplumber

        with pdfplumber.open(io.BytesIO(data)) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    if kind == "docx":
        import docx

        document = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in document.paragraphs)
    if kind == "txt":
        return data.decode("utf-8", errors="replace")
    raise ValueError(f"Unsupported mime type: {mime_type}")


def _classify_heading(line: str) -> str | None:
    norm = line.strip().lower().rstrip(":")
    if len(norm) > 40:
        return None
    for section, aliases in _SECTION_HEADINGS.items():
        if any(norm == a or norm.startswith(a) for a in aliases):
            return section
    return None


def heuristic_structure(text: str) -> dict[str, Any]:
    """Split raw text into a rough structured draft (offline-capable)."""
    lines = [ln.rstrip() for ln in text.splitlines()]
    contact = {
        "email": (_EMAIL_RE.search(text) or [None])[0] if _EMAIL_RE.search(text) else None,
        "phone": (_PHONE_RE.search(text).group() if _PHONE_RE.search(text) else None),
        "links": list({m.group() for m in _LINK_RE.finditer(text)}),
    }
    # First non-empty line is usually the name.
    full_name = next((ln.strip() for ln in lines if ln.strip()), None)

    sections: dict[str, list[str]] = {k: [] for k in _SECTION_HEADINGS}
    current: str | None = None
    for line in lines:
        heading = _classify_heading(line)
        if heading:
            current = heading
            continue
        if current and line.strip():
            sections[current].append(line.strip())

    return {
        "full_name": full_name,
        "contact": contact,
        "raw_sections": sections,
        "_parser": "heuristic",
    }


def parse_resume(data: bytes, mime_type: str) -> dict[str, Any]:
    """Top-level: validate, extract text, and produce a structured draft."""
    if len(data) > MAX_BYTES:
        raise ValueError("File exceeds the 10 MB limit.")
    if mime_type not in SUPPORTED_MIME:
        raise ValueError(f"Unsupported file type: {mime_type}")
    text = extract_text(data, mime_type)
    draft = heuristic_structure(text)
    draft["raw_text"] = text
    return draft
