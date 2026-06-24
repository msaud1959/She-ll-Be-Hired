"""Career knowledge base — the verified evidence tables (source of truth).

Mirrors the spec's entities and per-experience fields. Every evidence table
carries VerificationMixin so only user-confirmed facts feed generation.
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import Date, Enum as SAEnum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, TimestampMixin, UUIDMixin
from app.models.enums import SkillCategory, VerificationMixin


def _user_fk() -> Mapped[uuid.UUID]:
    return mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


class WorkExperience(Base, UUIDMixin, TimestampMixin, VerificationMixin):
    __tablename__ = "work_experiences"

    user_id: Mapped[uuid.UUID] = _user_fk()
    role_title: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_current: Mapped[bool] = mapped_column(default=False, nullable=False)
    industry: Mapped[str | None] = mapped_column(String(255), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    tasks: Mapped[list["ExperienceTask"]] = relationship(
        back_populates="experience", cascade="all, delete-orphan"
    )
    achievements: Mapped[list["Achievement"]] = relationship(
        back_populates="experience", cascade="all, delete-orphan"
    )
    skill_links: Mapped[list["ExperienceSkill"]] = relationship(
        back_populates="experience", cascade="all, delete-orphan"
    )


class ExperienceTask(Base, UUIDMixin, TimestampMixin, VerificationMixin):
    __tablename__ = "experience_tasks"

    work_experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work_experiences.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    tools: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)

    experience: Mapped[WorkExperience] = relationship(back_populates="tasks")


class Achievement(Base, UUIDMixin, TimestampMixin, VerificationMixin):
    __tablename__ = "achievements"

    user_id: Mapped[uuid.UUID] = _user_fk()
    work_experience_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work_experiences.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    statement: Mapped[str] = mapped_column(Text, nullable=False)

    experience: Mapped[WorkExperience | None] = relationship(back_populates="achievements")
    metrics: Mapped[list["Metric"]] = relationship(
        back_populates="achievement", cascade="all, delete-orphan"
    )


class Metric(Base, UUIDMixin, TimestampMixin):
    """Structured number behind an achievement.

    The ONLY place numbers come from — a generated figure must trace to a row
    here (ADR-0007). No VerificationMixin: a metric inherits its parent's status.
    """

    __tablename__ = "metrics"

    achievement_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("achievements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    label: Mapped[str] = mapped_column(String(255), nullable=False)  # e.g. "time saved"
    value: Mapped[str] = mapped_column(String(64), nullable=False)  # e.g. "30"
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)  # e.g. "%", "hours/wk"
    direction: Mapped[str | None] = mapped_column(String(16), nullable=True)  # increase|decrease

    achievement: Mapped[Achievement] = relationship(back_populates="metrics")


class Skill(Base, UUIDMixin, TimestampMixin, VerificationMixin):
    __tablename__ = "skills"

    user_id: Mapped[uuid.UUID] = _user_fk()
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[SkillCategory] = mapped_column(
        SAEnum(SkillCategory, name="skill_category"),
        default=SkillCategory.technical,
        nullable=False,
    )
    proficiency: Mapped[str | None] = mapped_column(String(32), nullable=True)

    experience_links: Mapped[list["ExperienceSkill"]] = relationship(
        back_populates="skill", cascade="all, delete-orphan"
    )


class ExperienceSkill(Base, UUIDMixin):
    __tablename__ = "experience_skills"

    work_experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work_experiences.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    experience: Mapped[WorkExperience] = relationship(back_populates="skill_links")
    skill: Mapped[Skill] = relationship(back_populates="experience_links")


class Education(Base, UUIDMixin, TimestampMixin, VerificationMixin):
    __tablename__ = "education"

    user_id: Mapped[uuid.UUID] = _user_fk()
    institution: Mapped[str] = mapped_column(String(255), nullable=False)
    qualification: Mapped[str | None] = mapped_column(String(255), nullable=True)
    field: Mapped[str | None] = mapped_column(String(255), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    grade: Mapped[str | None] = mapped_column(String(64), nullable=True)


class Project(Base, UUIDMixin, TimestampMixin, VerificationMixin):
    __tablename__ = "projects"

    user_id: Mapped[uuid.UUID] = _user_fk()
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    role: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tools: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    link: Mapped[str | None] = mapped_column(String(512), nullable=True)


class Certification(Base, UUIDMixin, TimestampMixin, VerificationMixin):
    __tablename__ = "certifications"

    user_id: Mapped[uuid.UUID] = _user_fk()
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    issuer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    credential_id: Mapped[str | None] = mapped_column(String(255), nullable=True)


class Volunteering(Base, UUIDMixin, TimestampMixin, VerificationMixin):
    __tablename__ = "volunteering"

    user_id: Mapped[uuid.UUID] = _user_fk()
    organisation: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class ResearchExperience(Base, UUIDMixin, TimestampMixin, VerificationMixin):
    __tablename__ = "research_experience"

    user_id: Mapped[uuid.UUID] = _user_fk()
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    institution: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    link: Mapped[str | None] = mapped_column(String(512), nullable=True)


class ExtracurricularActivity(Base, UUIDMixin, TimestampMixin, VerificationMixin):
    __tablename__ = "extracurricular_activities"

    user_id: Mapped[uuid.UUID] = _user_fk()
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
