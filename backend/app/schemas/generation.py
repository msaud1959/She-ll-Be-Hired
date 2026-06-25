from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, Field


class TemplateOut(BaseModel):
    id: uuid.UUID
    key: str
    name: str
    category: str
    description: str | None

    model_config = {"from_attributes": True}


class GenerationCreate(BaseModel):
    job_description_id: uuid.UUID
    template_key: str = "classic"
    output_types: list[str] = Field(default_factory=lambda: ["resume", "cover_letter"])
    include_cover_letter: bool = True
    target_length_pages: int | None = None


class GenerationOut(BaseModel):
    id: uuid.UUID
    doc_type: str
    status: str
    ats_score: float | None
    strategy: dict[str, Any] | None
    storage_key_pdf: str | None
    current_version_id: uuid.UUID | None

    model_config = {"from_attributes": True}


class DocumentVersionOut(BaseModel):
    id: uuid.UUID
    version_no: int
    created_by: str
    change_summary: str | None
    content: dict[str, Any]

    model_config = {"from_attributes": True}


class DocumentVersionSummary(BaseModel):
    id: uuid.UUID
    version_no: int
    created_by: str
    change_summary: str | None

    model_config = {"from_attributes": True}


class ChatEditRequest(BaseModel):
    instruction: str


class ChatEditResponse(BaseModel):
    change_summary: str
    new_info_detected: bool
    new_info_prompt: str | None = None
    version_no: int
    content: dict[str, Any]
