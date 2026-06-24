"""Cover Letter agent — tailored, human-sounding letter from real evidence."""

from __future__ import annotations

from typing import Any

from app.agents.base import render, shared_rules
from app.agents.llm_client import get_llm


def _stub_cover_letter(
    job: dict[str, Any], company: str, applicant: dict[str, Any], evidence: dict[str, Any]
) -> dict[str, Any]:
    name = applicant.get("full_name", "")
    title = job.get("title", "the role")
    top = evidence.get("ranked_experiences", [])[:2]
    exp_line = "; ".join(
        f"{e.get('role_title', '')} at {e.get('company', '')}" for e in top
    ) or "my experience"
    paragraphs = [
        f"I am applying for {title}{' at ' + company if company else ''}. The role's focus aligns closely with where I have spent my career, and I would bring that directly to your team.",
        f"Most relevantly, {exp_line} gave me hands-on experience with the responsibilities this role calls for. I focus on outcomes and have a track record of delivering work that matters to the business.",
        f"I would welcome the chance to discuss how my background fits {company or 'your team'} and what I could contribute from day one.",
    ]
    return {
        "greeting": "Dear Hiring Manager,",
        "paragraphs": paragraphs,
        "closing": "Kind regards,",
        "signoff_name": name,
        "plain_text": "Dear Hiring Manager,\n\n" + "\n\n".join(paragraphs) + f"\n\nKind regards,\n{name}",
    }


def write_cover_letter(
    *, job: dict[str, Any], company: str, applicant: dict[str, Any], evidence: dict[str, Any]
) -> dict[str, Any]:
    llm = get_llm()
    result = llm.complete_json(
        system=shared_rules(),
        user=render(
            "cover_letter", job=job, company=company, applicant=applicant, evidence=evidence
        ),
        tier="primary",
        stub=lambda: _stub_cover_letter(job, company, applicant, evidence),
    )
    return result.data or _stub_cover_letter(job, company, applicant, evidence)
