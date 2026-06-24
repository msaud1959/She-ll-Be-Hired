from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from pydantic import BaseModel


class ResumeOut(BaseModel):
    id: uuid.UUID
    filename: str
    parse_status: str
    parsed_payload: dict[str, Any] | None

    model_config = {"from_attributes": True}


class ProfileOut(BaseModel):
    full_name: str | None = None
    headline: str | None = None
    location: str | None = None
    phone: str | None = None
    links: dict[str, Any] = {}
    summary: str | None = None

    model_config = {"from_attributes": True}


class ProfileUpdate(BaseModel):
    full_name: str | None = None
    headline: str | None = None
    location: str | None = None
    phone: str | None = None
    links: dict[str, Any] | None = None
    summary: str | None = None


class WorkExperienceCreate(BaseModel):
    role_title: str
    company: str | None = None
    location: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool = False
    industry: str | None = None
    summary: str | None = None


class WorkExperienceOut(WorkExperienceCreate):
    id: uuid.UUID
    verification_status: str

    model_config = {"from_attributes": True}
