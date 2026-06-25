from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.chat_editor import apply_edit
from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.logging import get_logger
from app.models.career import Project, WorkExperience
from app.models.enums import DocumentType, GenerationStatus, VerificationStatus
from app.models.job import DocumentVersion, GeneratedDocument, JobDescription, LatexTemplate
from app.models.user import User, UserProfile
from app.schemas.generation import (
    ChatEditRequest,
    ChatEditResponse,
    DocumentVersionOut,
    DocumentVersionSummary,
    GenerationCreate,
    GenerationOut,
    TemplateOut,
)
from app.services import credits
from app.services.evidence import build_evidence_bundle
from app.services.generation import run_resume_pipeline
from app.services.storage import get_storage, new_key

router = APIRouter(tags=["generation"])
log = get_logger("api.generation")


@router.get("/templates", response_model=list[TemplateOut])
async def list_templates(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[LatexTemplate]:
    rows = (
        await db.execute(
            select(LatexTemplate).where(LatexTemplate.is_active.is_(True)).order_by(LatexTemplate.name)
        )
    ).scalars().all()
    return list(rows)


@router.post("/generations", response_model=GenerationOut, status_code=status.HTTP_201_CREATED)
async def create_generation(
    payload: GenerationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GeneratedDocument:
    jd = (
        await db.execute(
            select(JobDescription).where(
                JobDescription.id == payload.job_description_id,
                JobDescription.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if jd is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job description not found")

    template = (
        await db.execute(select(LatexTemplate).where(LatexTemplate.key == payload.template_key))
    ).scalar_one_or_none()
    if template is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown template '{payload.template_key}'")

    # Reserve a credit up-front; released on failure, committed on success.
    try:
        await credits.reserve_credit(db, user.id, amount=1)
    except credits.InsufficientCredits as exc:
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED, "Out of generation credits"
        ) from exc

    doc = GeneratedDocument(
        user_id=user.id,
        job_description_id=jd.id,
        doc_type=DocumentType.resume,
        template_id=template.id,
        status=GenerationStatus.processing,
    )
    db.add(doc)
    await db.flush()

    try:
        result = await _run_pipeline(db, user, jd, template, payload)
    except Exception as exc:  # noqa: BLE001 — any failure must release the credit
        await credits.release_credit(db, user.id, amount=1)
        doc.status = GenerationStatus.failed
        doc.error = str(exc)
        await db.flush()
        log.warning("generation_failed", error=str(exc))
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Generation failed") from exc

    # Persist version + optional PDF
    storage = get_storage()
    pdf_key = None
    if result.pdf_bytes:
        pdf_key = new_key(f"pdf/{user.id}", "resume.pdf")
        storage.put(pdf_key, result.pdf_bytes, "application/pdf")

    # Keep résumé sections at the top level (the chat editor + validator expect
    # that shape); attach the cover letter under a reserved key so the UI can show
    # it without disturbing résumé editing.
    version_content = dict(result.content)
    if result.cover_letter:
        version_content["_cover_letter"] = result.cover_letter

    version = DocumentVersion(
        generated_document_id=doc.id,
        version_no=1,
        content=version_content,
        latex_source=result.latex_source,
        storage_key_pdf=pdf_key,
        created_by="system",
        change_summary="initial generation",
    )
    db.add(version)
    await db.flush()

    doc.current_version_id = version.id
    doc.strategy = result.strategy
    doc.ats_score = result.ats.get("score")
    doc.storage_key_pdf = pdf_key
    doc.status = GenerationStatus.done

    # Success → commit the reserved credit.
    await credits.commit_credit(db, user.id, amount=1)
    await db.flush()
    return doc


async def _run_pipeline(db, user, jd, template, payload):
    profile = (
        await db.execute(select(UserProfile).where(UserProfile.user_id == user.id))
    ).scalar_one_or_none()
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
    applicant = {
        "full_name": profile.full_name if profile else "",
        "headline": profile.headline if profile else "",
        "location": profile.location if profile else "",
        "phone": profile.phone if profile else "",
        "links": (profile.links if profile else {}) or {},
    }
    return run_resume_pipeline(
        job_analysis=jd.analysis or {},
        evidence_bundle=bundle,
        evidence_index=bundle["evidence_index"],
        applicant=applicant,
        template_file=template.file_path,
        company=jd.company or "",
        include_cover_letter=payload.include_cover_letter,
        render=True,
    )


@router.get("/generations", response_model=list[GenerationOut])
async def list_generations(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[GeneratedDocument]:
    rows = (
        await db.execute(
            select(GeneratedDocument)
            .where(GeneratedDocument.user_id == user.id)
            .order_by(GeneratedDocument.created_at.desc())
        )
    ).scalars().all()
    return list(rows)


@router.get("/generations/{gen_id}", response_model=GenerationOut)
async def get_generation(
    gen_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> GeneratedDocument:
    doc = await _load_doc(db, gen_id, user.id)
    return doc


@router.get("/generations/{gen_id}/versions/current", response_model=DocumentVersionOut)
async def current_version(
    gen_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> DocumentVersion:
    doc = await _load_doc(db, gen_id, user.id)
    version = (
        await db.execute(
            select(DocumentVersion)
            .where(DocumentVersion.generated_document_id == doc.id)
            .order_by(DocumentVersion.version_no.desc())
        )
    ).scalars().first()
    if version is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No version yet")
    return version


@router.get("/generations/{gen_id}/versions", response_model=list[DocumentVersionSummary])
async def list_versions(
    gen_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[DocumentVersion]:
    doc = await _load_doc(db, gen_id, user.id)
    rows = (
        await db.execute(
            select(DocumentVersion)
            .where(DocumentVersion.generated_document_id == doc.id)
            .order_by(DocumentVersion.version_no.desc())
        )
    ).scalars().all()
    return list(rows)


@router.post("/generations/{gen_id}/chat", response_model=ChatEditResponse)
async def chat_edit(
    gen_id: str,
    payload: ChatEditRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatEditResponse:
    doc = await _load_doc(db, gen_id, user.id)
    current = (
        await db.execute(
            select(DocumentVersion)
            .where(DocumentVersion.generated_document_id == doc.id)
            .order_by(DocumentVersion.version_no.desc())
        )
    ).scalars().first()
    if current is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No document version to edit")

    edit = apply_edit(document=current.content, evidence={}, instruction=payload.instruction)
    new_version = DocumentVersion(
        generated_document_id=doc.id,
        version_no=current.version_no + 1,
        content=edit.get("updated_document", current.content),
        created_by="chat_edit",
        change_summary=edit.get("change_summary", "edit"),
    )
    db.add(new_version)
    await db.flush()
    doc.current_version_id = new_version.id
    await db.flush()

    return ChatEditResponse(
        change_summary=edit.get("change_summary", "edit"),
        new_info_detected=bool(edit.get("new_info_detected")),
        new_info_prompt=edit.get("new_info_prompt"),
        version_no=new_version.version_no,
        content=new_version.content,
    )


async def _load_doc(db: AsyncSession, gen_id: str, user_id: uuid.UUID) -> GeneratedDocument:
    doc = (
        await db.execute(
            select(GeneratedDocument).where(
                GeneratedDocument.id == gen_id, GeneratedDocument.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Generation not found")
    return doc
