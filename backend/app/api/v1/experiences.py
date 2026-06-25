"""Career knowledge-base evidence endpoints.

Lets the knowledge base be populated and — crucially — *confirmed*. Only
`verified` evidence feeds generation (ADR-0007), so the confirm endpoint is what
turns parsed/entered drafts into usable evidence.

The MVP exposes work experiences fully (create/list/confirm/delete); the same
pattern extends to the other evidence types (projects, skills, …) which share the
VerificationMixin.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.models.career import WorkExperience
from app.models.enums import EvidenceSource, VerificationStatus
from app.models.user import User
from app.schemas.profile import WorkExperienceCreate, WorkExperienceOut

router = APIRouter(prefix="/experiences", tags=["knowledge-base"])


@router.post("", response_model=WorkExperienceOut, status_code=status.HTTP_201_CREATED)
async def create_experience(
    payload: WorkExperienceCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkExperience:
    exp = WorkExperience(
        user_id=user.id,
        source=EvidenceSource.user_manual,
        verification_status=VerificationStatus.unconfirmed,
        **payload.model_dump(),
    )
    db.add(exp)
    await db.flush()
    return exp


@router.get("", response_model=list[WorkExperienceOut])
async def list_experiences(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[WorkExperience]:
    rows = (
        await db.execute(
            select(WorkExperience)
            .where(WorkExperience.user_id == user.id)
            .order_by(WorkExperience.start_date.desc().nullslast())
        )
    ).scalars().all()
    return list(rows)


@router.post("/{exp_id}/confirm", response_model=WorkExperienceOut)
async def confirm_experience(
    exp_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkExperience:
    """Mark a work experience as verified so it becomes eligible for generation."""
    exp = await _owned(db, exp_id, user.id)
    exp.verification_status = VerificationStatus.verified
    await db.flush()
    return exp


@router.delete("/{exp_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experience(
    exp_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    exp = await _owned(db, exp_id, user.id)
    await db.delete(exp)


async def _owned(db: AsyncSession, exp_id: uuid.UUID, user_id: uuid.UUID) -> WorkExperience:
    exp = (
        await db.execute(
            select(WorkExperience).where(
                WorkExperience.id == exp_id, WorkExperience.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    if exp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Experience not found")
    return exp
