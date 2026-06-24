from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.logging import get_logger
from app.models.enums import ParseStatus
from app.models.resume import Resume
from app.models.user import User, UserProfile
from app.schemas.profile import ProfileOut, ProfileUpdate, ResumeOut
from app.services import resume_parser
from app.services.storage import get_storage, new_key

router = APIRouter(tags=["profile"])
log = get_logger("api.profile")


@router.post("/resumes", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Resume:
    data = await file.read()
    if len(data) > resume_parser.MAX_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File exceeds 10 MB")
    if file.content_type not in resume_parser.SUPPORTED_MIME:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            f"Unsupported type {file.content_type}; use PDF, DOCX, or TXT",
        )

    storage = get_storage()
    key = new_key(f"resumes/{user.id}", file.filename or "resume")
    storage.put(key, data, file.content_type)

    resume = Resume(
        user_id=user.id,
        storage_key=key,
        filename=file.filename or "resume",
        mime_type=file.content_type,
        size_bytes=len(data),
        parse_status=ParseStatus.processing,
    )
    db.add(resume)
    await db.flush()

    # Parse inline (the parser is fast + offline-capable). In production this is
    # enqueued to a worker; the API contract (202 + poll) is unchanged.
    try:
        resume.parsed_payload = resume_parser.parse_resume(data, file.content_type)
        resume.parse_status = ParseStatus.done
    except Exception as exc:  # noqa: BLE001
        resume.parse_status = ParseStatus.failed
        resume.error = str(exc)
        log.warning("resume_parse_failed", error=str(exc))

    await db.flush()
    return resume


@router.get("/resumes/{resume_id}", response_model=ResumeOut)
async def get_resume(
    resume_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> Resume:
    resume = (
        await db.execute(
            select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id)
        )
    ).scalar_one_or_none()
    if resume is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found")
    return resume


@router.get("/profile", response_model=ProfileOut)
async def get_profile(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> UserProfile:
    profile = (
        await db.execute(select(UserProfile).where(UserProfile.user_id == user.id))
    ).scalar_one_or_none()
    if profile is None:
        profile = UserProfile(user_id=user.id, links={})
        db.add(profile)
        await db.flush()
    return profile


@router.patch("/profile", response_model=ProfileOut)
async def update_profile(
    payload: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserProfile:
    profile = (
        await db.execute(select(UserProfile).where(UserProfile.user_id == user.id))
    ).scalar_one_or_none()
    if profile is None:
        profile = UserProfile(user_id=user.id, links={})
        db.add(profile)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    await db.flush()
    return profile
