"""Résumé Writer agent — writes evidence-tagged sections from the strategy."""

from __future__ import annotations

from typing import Any

from app.agents.base import render, shared_rules
from app.agents.llm_client import get_llm


def _stub_resume(
    strategy: dict[str, Any], evidence: dict[str, Any], keywords: list[str]
) -> dict[str, Any]:
    """Offline writer: assembles bullets directly from verified evidence so the
    output is always evidence-grounded (and passes the validation gate)."""
    included = {r["work_experience_id"] for r in strategy.get("roles", []) if r["decision"] != "exclude"}
    experiences = []
    for exp in evidence.get("ranked_experiences", []):
        if exp.get("id") not in included:
            continue
        bullets = []
        for item in exp.get("evidence_items", []):
            bullets.append({"text": item.get("text", ""), "evidence_ids": [item.get("id")]})
        experiences.append({
            "work_experience_id": exp.get("id"),
            "role_title": exp.get("role_title", ""),
            "company": exp.get("company", ""),
            "location": exp.get("location", ""),
            "dates": exp.get("dates", ""),
            "bullets": bullets,
        })
    return {
        "summary": strategy.get("summary_angle", ""),
        "skills": strategy.get("feature_skills", [])[:12],
        "experience": experiences,
        "education": evidence.get("education", []),
        "projects": [
            {"name": p.get("name", ""),
             "bullets": [{"text": p.get("description", ""), "evidence_ids": [p.get("id")]}]}
            for p in evidence.get("ranked_projects", [])[:3]
        ],
        "certifications": evidence.get("certifications", []),
        "optional": {"volunteering": [], "research": []},
    }


def write_resume(
    *, strategy: dict[str, Any], evidence: dict[str, Any], keywords: list[str]
) -> dict[str, Any]:
    llm = get_llm()
    result = llm.complete_json(
        system=shared_rules(),
        user=render("resume_writer", strategy=strategy, evidence=evidence, keywords=keywords),
        tier="primary",
        stub=lambda: _stub_resume(strategy, evidence, keywords),
    )
    return result.data or _stub_resume(strategy, evidence, keywords)
