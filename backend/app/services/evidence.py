"""Bridge between the DB evidence models and the matching/generation layers.

Builds the "evidence bundle" the strategy/writer agents consume and the
"evidence index" the validation gate checks against. Reads only scalar columns of
the passed ORM objects (no lazy relationship traversal) so it is safe to call with
objects loaded in an async session; callers eager-load tasks/achievements when
richer per-bullet evidence is wanted.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from app.services.embeddings import get_embeddings_provider
from app.services.matching import EvidenceCandidate, rank_candidates


def _date_range(start: date | None, end: date | None, is_current: bool) -> str:
    s = start.strftime("%b %Y") if start else ""
    e = "Present" if is_current else (end.strftime("%b %Y") if end else "")
    return f"{s} – {e}".strip(" –")


def _experience_text(exp: Any) -> str:
    parts = [exp.role_title or "", exp.company or "", exp.industry or "", exp.summary or ""]
    return " ".join(p for p in parts if p)


def _job_text(analysis: dict[str, Any]) -> str:
    keys = ("title", "required_skills", "preferred_skills", "responsibilities", "keywords", "tools")
    chunks: list[str] = []
    for k in keys:
        v = analysis.get(k)
        if isinstance(v, list):
            chunks.extend(str(x) for x in v)
        elif v:
            chunks.append(str(v))
    return " ".join(chunks)


def build_evidence_bundle(
    analysis: dict[str, Any], experiences: list[Any], projects: list[Any]
) -> dict[str, Any]:
    embedder = get_embeddings_provider()
    job_keywords = (analysis.get("keywords") or []) + (analysis.get("ats_keywords") or [])
    job_vec = embedder.embed([_job_text(analysis) or "role"])[0]

    # Rank experiences
    exp_texts = [_experience_text(e) or "experience" for e in experiences]
    exp_vecs = embedder.embed(exp_texts) if experiences else []
    exp_candidates = [
        EvidenceCandidate(
            id=str(e.id),
            text=exp_texts[i],
            embedding=exp_vecs[i],
            keywords=[e.industry or "", e.role_title or ""],
            end_date=None if e.is_current else e.end_date,
            extra={
                "role_title": e.role_title,
                "company": e.company,
                "location": e.location,
                "dates": _date_range(e.start_date, e.end_date, e.is_current),
                "evidence_items": [{"id": str(e.id), "text": e.summary or e.role_title or ""}],
            },
        )
        for i, e in enumerate(experiences)
    ]
    ranked_experiences = rank_candidates(exp_candidates, job_vec, job_keywords)

    # Rank projects
    proj_texts = [f"{p.name or ''} {p.description or ''}".strip() or "project" for p in projects]
    proj_vecs = embedder.embed(proj_texts) if projects else []
    proj_candidates = [
        EvidenceCandidate(
            id=str(p.id),
            text=proj_texts[i],
            embedding=proj_vecs[i],
            keywords=list(p.tools or []),
            extra={"name": p.name, "description": p.description},
        )
        for i, p in enumerate(projects)
    ]
    ranked_projects = rank_candidates(proj_candidates, job_vec, job_keywords)

    # Evidence index for the validation gate: every verified item is allowed.
    evidence_index: dict[str, dict[str, Any]] = {}
    for e in experiences:
        evidence_index[str(e.id)] = {
            "text": _experience_text(e),
            "verified": True,
            "metrics": [],
        }
    for p in projects:
        evidence_index[str(p.id)] = {
            "text": f"{p.name or ''} {p.description or ''}".strip(),
            "verified": True,
            "metrics": [],
        }

    return {
        "ranked_experiences": ranked_experiences,
        "ranked_projects": ranked_projects,
        "evidence_index": evidence_index,
        "education": [],
        "certifications": [],
    }
