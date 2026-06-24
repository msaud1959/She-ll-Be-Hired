"""Generation pipeline orchestrator.

Ties the agents and services into the sequence from architecture.md §3:
  strategy → write → validate (anti-fabrication gate) → render → ATS.

This function is deliberately I/O-light: it takes prepared dicts (evidence,
job analysis, applicant) and returns a structured result. The worker is
responsible for loading evidence from the DB, persisting the result, and the
credit reserve/commit. Keeping it this way makes the whole pipeline runnable and
testable offline (with stub agents and a graceful render fallback).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.agents.cover_letter import write_cover_letter
from app.agents.resume_strategy import build_strategy
from app.agents.resume_writer import write_resume
from app.core.logging import get_logger
from app.services.ats_checker import check_ats
from app.services.latex_renderer import LatexRenderError, render_pdf
from app.services.validation import validate_resume_content

log = get_logger("services.generation")


@dataclass
class GenerationResult:
    strategy: dict[str, Any]
    content: dict[str, Any]
    validation: dict[str, Any]
    ats: dict[str, Any]
    cover_letter: dict[str, Any] | None = None
    latex_source: str | None = None
    pdf_bytes: bytes | None = None
    rendered: bool = False
    warnings: list[str] = field(default_factory=list)


def _sanitise_unsupported(content: dict[str, Any], validation) -> dict[str, Any]:
    """Strip bullets the validator flagged as containing unsupported claims.

    Errors should already have blocked the writer's output upstream; this is the
    final safety net so nothing unsupported reaches the PDF.
    """
    bad_locations = {i.location for i in validation.issues if i.severity == "error"}
    if not bad_locations:
        return content
    for i, exp in enumerate(content.get("experience", [])):
        exp["bullets"] = [
            b for j, b in enumerate(exp.get("bullets", []))
            if f"experience[{i}].bullets[{j}]" not in bad_locations
        ]
    return content


def run_resume_pipeline(
    *,
    job_analysis: dict[str, Any],
    evidence_bundle: dict[str, Any],
    evidence_index: dict[str, dict[str, Any]],
    applicant: dict[str, Any],
    template_file: str,
    company: str = "",
    include_cover_letter: bool = True,
    render: bool = True,
) -> GenerationResult:
    warnings: list[str] = []

    # 1. Strategy
    strategy = build_strategy(job=job_analysis, evidence=evidence_bundle)

    # 2. Write résumé sections
    keywords = strategy.get("keywords_to_include", [])
    content = write_resume(strategy=strategy, evidence=evidence_bundle, keywords=keywords)

    # 3. Anti-fabrication validation gate
    validation = validate_resume_content(content, evidence_index)
    if not validation.ok:
        warnings.append(f"{len(validation.errors)} unsupported claim(s) stripped before render")
        content = _sanitise_unsupported(content, validation)

    # 4. Cover letter (optional)
    cover = None
    if include_cover_letter:
        cover = write_cover_letter(
            job=job_analysis, company=company, applicant=applicant, evidence=evidence_bundle
        )

    # 5. ATS check
    ats = check_ats(content, job_analysis.get("ats_keywords", [])).to_dict()

    # 6. Render (graceful if tectonic is unavailable, e.g. API-only env)
    latex_source = None
    pdf_bytes = None
    rendered = False
    if render:
        try:
            latex_source, pdf_bytes = render_pdf(
                template_file, _render_context(content, applicant)
            )
            rendered = True
        except LatexRenderError as exc:
            warnings.append(f"render skipped: {exc}")
            log.warning("pipeline_render_skipped", error=str(exc))

    return GenerationResult(
        strategy=strategy,
        content=content,
        validation=validation.to_dict(),
        ats=ats,
        cover_letter=cover,
        latex_source=latex_source,
        pdf_bytes=pdf_bytes,
        rendered=rendered,
        warnings=warnings,
    )


def _render_context(content: dict[str, Any], applicant: dict[str, Any]) -> dict[str, Any]:
    """Shape the data the LaTeX templates expect."""
    return {
        "name": applicant.get("full_name", ""),
        "headline": applicant.get("headline", ""),
        "location": applicant.get("location", ""),
        "email": applicant.get("email", ""),
        "phone": applicant.get("phone", ""),
        "links": applicant.get("links", {}),
        "summary": content.get("summary", ""),
        "skills": content.get("skills", []),
        "experience": content.get("experience", []),
        "education": content.get("education", []),
        "projects": content.get("projects", []),
        "certifications": content.get("certifications", []),
    }
