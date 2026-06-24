from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.jd_analyzer import analyze_job_description
from app.api.deps import get_current_user
from app.core.db import get_db
from app.models.enums import ParseStatus, VerificationStatus
from app.models.career import Project, WorkExperience
from app.models.job import JobDescription
from app.models.user import User
from app.schemas.job import JobDescriptionCreate, JobDescriptionOut, MatchResult
from app.services.evidence import build_evidence_bundle

router = APIRouter(prefix="/job-descriptions", tags=["jobs"])


@router.post("", response_model=JobDescriptionOut, status_code=status.HTTP_201_CREATED)
async def create_job_description(
    payload: JobDescriptionCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JobDescription:
    jd = JobDescription(
        user_id=user.id,
        raw_text=payload.raw_text,
        company=payload.company,
        title=payload.title,
        analysis_status=ParseStatus.processing,
    )
    db.add(jd)
    await db.flush()

    # Analyse inline (agent is offline-capable). Production: enqueue + poll.
    analysis = analyze_job_description(payload.raw_text)
    jd.analysis = analysis
    jd.title = jd.title or analysis.get("title")
    jd.company = jd.company or analysis.get("company")
    jd.analysis_status = ParseStatus.done
    await db.flush()
    return jd


@router.get("", response_model=list[JobDescriptionOut])
async def list_job_descriptions(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[JobDescription]:
    rows = (
        await db.execute(
            select(JobDescription)
            .where(JobDescription.user_id == user.id)
            .order_by(JobDescription.created_at.desc())
        )
    ).scalars().all()
    return list(rows)


@router.get("/{jd_id}", response_model=JobDescriptionOut)
async def get_job_description(
    jd_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> JobDescription:
    jd = (
        await db.execute(
            select(JobDescription).where(
                JobDescription.id == jd_id, JobDescription.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if jd is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job description not found")
    return jd


@router.post("/{jd_id}/match", response_model=MatchResult)
async def match_job_description(
    jd_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> MatchResult:
    """Rank the user's verified evidence against the job (FR-MATCH)."""
    jd = (
        await db.execute(
            select(JobDescription).where(
                JobDescription.id == jd_id, JobDescription.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if jd is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job description not found")

    experiences = (
        await db.execute(
            select(WorkExperience).where(
                WorkExperience.user_id == user.id,
                WorkExperience.verification_status == VerificationStatus.verified,
            )
        )
    ).scalars().all()
    projects = (
        await db.execute(
            select(Project).where(
                Project.user_id == user.id,
                Project.verification_status == VerificationStatus.verified,
            )
        )
    ).scalars().all()

    bundle = build_evidence_bundle(jd.analysis or {}, list(experiences), list(projects))
    return MatchResult(
        job_description_id=jd.id,
        ranked_experiences=bundle["ranked_experiences"],
        ranked_projects=bundle["ranked_projects"],
    )
