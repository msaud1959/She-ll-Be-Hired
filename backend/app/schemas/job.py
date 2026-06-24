from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel


class JobDescriptionCreate(BaseModel):
    raw_text: str
    company: str | None = None
    title: str | None = None


class JobDescriptionOut(BaseModel):
    id: uuid.UUID
    company: str | None
    title: str | None
    analysis: dict[str, Any] | None
    analysis_status: str

    model_config = {"from_attributes": True}


class MatchItem(BaseModel):
    id: str
    text: str
    score: float


class MatchResult(BaseModel):
    job_description_id: uuid.UUID
    ranked_experiences: list[dict[str, Any]]
    ranked_projects: list[dict[str, Any]]
