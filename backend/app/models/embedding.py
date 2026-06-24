from __future__ import annotations

import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import settings
from app.core.db import Base, TimestampMixin, UUIDMixin


class Embedding(Base, UUIDMixin, TimestampMixin):
    """Polymorphic vector index over the evidence tables.

    Points back to a canonical row via (owner_type, owner_id). Retrieval returns
    structured rows joined from these hits — vectors never replace the truth
    (ADR-0003).
    """

    __tablename__ = "embeddings"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    owner_type: Mapped[str] = mapped_column(String(64), nullable=False)  # e.g. work_experience
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)  # the embedded text
    embedding: Mapped[list[float]] = mapped_column(
        Vector(settings.embeddings_dimensions), nullable=False
    )
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    dims: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        Index("ix_embeddings_user_owner", "user_id", "owner_type"),
        # HNSW cosine index for fast approximate nearest-neighbour search.
        Index(
            "ix_embeddings_vector_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )
