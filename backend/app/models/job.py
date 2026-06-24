from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Boolean, Enum as SAEnum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin, UUIDMixin
from app.models.enums import DocumentType, GenerationStatus, ParseStatus


class JobDescription(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "job_descriptions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Structured analysis: required/preferred skills, keywords, tools, seniority,
    # industry, soft_skills, selection_criteria, ats_keywords, responsibilities.
    analysis: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    analysis_status: Mapped[ParseStatus] = mapped_column(
        SAEnum(ParseStatus, name="parse_status"),
        default=ParseStatus.pending,
        nullable=False,
    )


class LatexTemplate(Base, UUIDMixin, TimestampMixin):
    """System-owned reference data; seeded from backend/latex_templates/."""

    __tablename__ = "latex_templates"

    key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    engine: Mapped[str] = mapped_column(String(32), default="tectonic", nullable=False)
    file_path: Mapped[str] = mapped_column(String(256), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class GeneratedDocument(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "generated_documents"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_description_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    doc_type: Mapped[DocumentType] = mapped_column(
        SAEnum(DocumentType, name="document_type"), nullable=False
    )
    template_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("latex_templates.id", ondelete="SET NULL"),
        nullable=True,
    )
    # The résumé strategy (include/shorten/cut decisions, keywords) — the plan.
    strategy: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    ats_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[GenerationStatus] = mapped_column(
        SAEnum(GenerationStatus, name="generation_status"),
        default=GenerationStatus.queued,
        nullable=False,
    )
    error: Mapped[str | None] = mapped_column(String, nullable=True)
    storage_key_pdf: Mapped[str | None] = mapped_column(String(512), nullable=True)
    current_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    versions: Mapped[list["DocumentVersion"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentVersion.version_no",
    )


class DocumentVersion(Base, UUIDMixin, TimestampMixin):
    """Immutable snapshot. Every chat edit appends a new version."""

    __tablename__ = "document_versions"

    generated_document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("generated_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    # Structured sections (summary, skills, experience[...], etc.) with evidence ids.
    content: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    latex_source: Mapped[str | None] = mapped_column(Text, nullable=True)
    storage_key_pdf: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_by: Mapped[str] = mapped_column(String(32), default="system", nullable=False)
    change_summary: Mapped[str | None] = mapped_column(String(512), nullable=True)

    document: Mapped[GeneratedDocument] = relationship(back_populates="versions")
