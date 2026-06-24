"""Shared enums and the verification/provenance mixin.

The verification columns are central to the anti-fabrication guarantee
(ADR-0007): only `verified` evidence is eligible for generation.
"""

from __future__ import annotations

import enum

from sqlalchemy import Enum as SAEnum
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column


class VerificationStatus(str, enum.Enum):
    unconfirmed = "unconfirmed"
    verified = "verified"
    rejected = "rejected"


class EvidenceSource(str, enum.Enum):
    resume_parse = "resume_parse"
    user_questionnaire = "user_questionnaire"
    user_manual = "user_manual"
    chat_edit = "chat_edit"


class ParseStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    done = "done"
    failed = "failed"


class DocumentType(str, enum.Enum):
    resume = "resume"
    cover_letter = "cover_letter"
    linkedin = "linkedin"
    career_summary = "career_summary"
    recruiter_message = "recruiter_message"
    email_application = "email_application"


class GenerationStatus(str, enum.Enum):
    queued = "queued"
    processing = "processing"
    done = "done"
    failed = "failed"


class SkillCategory(str, enum.Enum):
    technical = "technical"
    tool = "tool"
    soft = "soft"
    domain = "domain"


class VerificationMixin:
    """Adds verification_status + source to any evidence table."""

    verification_status: Mapped[VerificationStatus] = mapped_column(
        SAEnum(VerificationStatus, name="verification_status"),
        default=VerificationStatus.unconfirmed,
        nullable=False,
        index=True,
    )
    source: Mapped[EvidenceSource] = mapped_column(
        SAEnum(EvidenceSource, name="evidence_source"),
        default=EvidenceSource.resume_parse,
        nullable=False,
    )
    # Free-form note on where/how the fact was captured (e.g. questionnaire id)
    source_detail: Mapped[str | None] = mapped_column(String(255), nullable=True)
