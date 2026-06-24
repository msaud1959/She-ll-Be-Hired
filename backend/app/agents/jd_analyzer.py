"""JD Analyzer agent — job ad → structured requirements.

The offline stub uses lightweight keyword heuristics so the pipeline produces a
sensible analysis without a model. With a key set, the LLM does the real work.
"""

from __future__ import annotations

import re
from typing import Any

from app.agents.base import render, shared_rules
from app.agents.llm_client import get_llm

# A compact, real-world skill/tool lexicon for the offline heuristic extractor.
_TOOL_LEXICON = [
    "python", "java", "javascript", "typescript", "c#", "c++", "go", "rust", "sql",
    "react", "next.js", "node", "django", "fastapi", "spring", "flask",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform",
    "postgres", "postgresql", "mysql", "mongodb", "redis",
    "jira", "confluence", "agile", "scrum", "power bi", "tableau", "excel",
    "salesforce", "sap", "snowflake", "spark", "kafka", "git",
]
_SOFT_SKILLS = [
    "communication", "stakeholder", "leadership", "collaboration", "problem solving",
    "analytical", "attention to detail", "time management", "teamwork",
]
_SENIORITY = {
    "intern": "intern", "graduate": "junior", "junior": "junior", "mid": "mid",
    "senior": "senior", "lead": "lead", "principal": "lead", "manager": "manager",
    "head of": "director", "director": "director",
}


def _heuristic_analysis(jd_text: str) -> dict[str, Any]:
    low = jd_text.lower()
    tools = sorted({t for t in _TOOL_LEXICON if t in low})
    soft = sorted({s for s in _SOFT_SKILLS if s in low})
    seniority = next((v for k, v in _SENIORITY.items() if k in low), None)
    # First non-empty line is usually the title.
    title = next((ln.strip() for ln in jd_text.splitlines() if ln.strip()), "Role")[:120]
    # Responsibility-ish bullet lines.
    responsibilities = [
        re.sub(r"^[\-\*••\s]+", "", ln).strip()
        for ln in jd_text.splitlines()
        if re.match(r"^\s*[\-\*••]", ln)
    ][:10]
    return {
        "title": title,
        "company": None,
        "seniority": seniority,
        "industry": None,
        "required_skills": tools[: max(1, len(tools) // 2)],
        "preferred_skills": tools[max(1, len(tools) // 2) :],
        "responsibilities": responsibilities,
        "tools": tools,
        "soft_skills": soft,
        "selection_criteria": [],
        "keywords": tools + soft,
        "ats_keywords": tools,
    }


def analyze_job_description(jd_text: str) -> dict[str, Any]:
    llm = get_llm()
    result = llm.complete_json(
        system=shared_rules(),
        user=render("jd_analyzer", jd_text=jd_text),
        tier="fast",
        stub=lambda: _heuristic_analysis(jd_text),
    )
    data = result.data or _heuristic_analysis(jd_text)
    data["_meta"] = {"offline": result.offline, "cost_aud": result.cost_aud}
    return data
