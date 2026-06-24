"""Model registry.

Importing this package imports every model so SQLAlchemy's metadata and Alembic
autogeneration see all tables. Keep this list complete.
"""

from app.core.db import Base
from app.models.billing import (
    GenerationCredit,
    Payment,
    PaymentKind,
    PaymentStatus,
    Subscription,
    SubscriptionStatus,
)
from app.models.career import (
    Achievement,
    Certification,
    Education,
    ExperienceSkill,
    ExperienceTask,
    ExtracurricularActivity,
    Metric,
    Project,
    ResearchExperience,
    Skill,
    Volunteering,
    WorkExperience,
)
from app.models.chat import ChatKind, ChatMessage, ChatRole, ChatSession
from app.models.embedding import Embedding
from app.models.enums import (
    DocumentType,
    EvidenceSource,
    GenerationStatus,
    ParseStatus,
    SkillCategory,
    VerificationStatus,
)
from app.models.job import DocumentVersion, GeneratedDocument, JobDescription, LatexTemplate
from app.models.resume import Resume
from app.models.user import User, UserProfile

__all__ = [
    "Base",
    # user
    "User",
    "UserProfile",
    # resume
    "Resume",
    # career
    "WorkExperience",
    "ExperienceTask",
    "Achievement",
    "Metric",
    "Skill",
    "ExperienceSkill",
    "Education",
    "Project",
    "Certification",
    "Volunteering",
    "ResearchExperience",
    "ExtracurricularActivity",
    # job / generation
    "JobDescription",
    "LatexTemplate",
    "GeneratedDocument",
    "DocumentVersion",
    # chat
    "ChatSession",
    "ChatMessage",
    "ChatKind",
    "ChatRole",
    # embedding
    "Embedding",
    # billing
    "GenerationCredit",
    "Subscription",
    "Payment",
    "PaymentKind",
    "PaymentStatus",
    "SubscriptionStatus",
    # enums
    "VerificationStatus",
    "EvidenceSource",
    "ParseStatus",
    "DocumentType",
    "GenerationStatus",
    "SkillCategory",
]
