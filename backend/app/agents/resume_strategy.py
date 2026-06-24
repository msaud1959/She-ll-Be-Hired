"""Résumé Strategy agent — decide what to include/shorten/cut before writing."""

from __future__ import annotations

from typing import Any

from app.agents.base import render, shared_rules
from app.agents.llm_client import get_llm


def _stub_strategy(job: dict[str, Any], evidence: dict[str, Any]) -> dict[str, Any]:
    ranked = evidence.get("ranked_experiences", [])
    roles = []
    for i, exp in enumerate(ranked):
        score = exp.get("score", 0.0)
        decision = "include" if score >= 0.45 else ("shorten" if score >= 0.25 else "exclude")
        roles.append({
            "work_experience_id": exp.get("id"),
            "decision": decision,
            "reason": f"relevance score {score:.2f}",
            "order": i,
        })
    keywords = job.get("ats_keywords") or job.get("keywords") or []
    return {
        "roles": roles,
        "feature_projects": [p.get("id") for p in evidence.get("ranked_projects", [])[:3]],
        "feature_skills": (job.get("required_skills") or [])[:10],
        "keywords_to_include": keywords[:12],
        "template_category": _category_for(job),
        "target_length_pages": 1 if len([r for r in roles if r["decision"] == "include"]) <= 3 else 2,
        "summary_angle": f"Positioned for {job.get('title', 'the role')} using the strongest relevant evidence.",
    }


def _category_for(job: dict[str, Any]) -> str:
    title = (job.get("title") or "").lower()
    if any(t in title for t in ("developer", "engineer", "software", "data")):
        return "technical"
    if any(t in title for t in ("analyst", "project", "product", "manager")):
        return "business"
    if any(t in title for t in ("research", "phd", "postdoc")):
        return "academic"
    return "classic"


def build_strategy(*, job: dict[str, Any], evidence: dict[str, Any]) -> dict[str, Any]:
    llm = get_llm()
    result = llm.complete_json(
        system=shared_rules(),
        user=render("resume_strategy", job=job, evidence=evidence),
        tier="primary",
        stub=lambda: _stub_strategy(job, evidence),
    )
    return result.data or _stub_strategy(job, evidence)
