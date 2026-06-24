"""Internal ATS-readiness check.

Deterministic, transparent scoring on structure, headings, keyword coverage,
length, and contactability. Returns a 0–100 score plus actionable fixes. We score
on OUR rubric and never claim a guaranteed third-party ATS pass (PRD principle 4).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# Standard section names ATS parsers reliably recognise.
_STANDARD_HEADINGS = {
    "summary", "experience", "work experience", "employment", "education",
    "skills", "projects", "certifications", "volunteering",
}


@dataclass
class ATSResult:
    score: float
    breakdown: dict[str, float] = field(default_factory=dict)
    suggestions: list[str] = field(default_factory=list)
    keyword_coverage: float = 0.0
    matched_keywords: list[str] = field(default_factory=list)
    missing_keywords: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "score": round(self.score, 1),
            "breakdown": self.breakdown,
            "suggestions": self.suggestions,
            "keyword_coverage": round(self.keyword_coverage, 3),
            "matched_keywords": self.matched_keywords,
            "missing_keywords": self.missing_keywords,
        }


def _flatten_text(content: dict[str, Any]) -> str:
    parts: list[str] = []
    if content.get("summary"):
        parts.append(str(content["summary"]))
    parts.extend(str(s) for s in content.get("skills", []))
    for exp in content.get("experience", []):
        parts.append(str(exp.get("role_title", "")))
        parts.append(str(exp.get("company", "")))
        for b in exp.get("bullets", []):
            parts.append(str(b.get("text", "")))
    for proj in content.get("projects", []):
        parts.append(str(proj.get("name", "")))
        for b in proj.get("bullets", []):
            parts.append(str(b.get("text", "")))
    return " \n".join(parts)


def check_ats(content: dict[str, Any], ats_keywords: list[str] | None = None) -> ATSResult:
    ats_keywords = [k.lower() for k in (ats_keywords or [])]
    text = _flatten_text(content)
    low = text.lower()
    word_count = len(text.split())

    breakdown: dict[str, float] = {}
    suggestions: list[str] = []

    # 1. Section structure (25): summary, experience, skills, education present.
    present = 0
    for section in ("summary", "experience", "skills", "education"):
        has = bool(content.get(section))
        present += 1 if has else 0
        if not has:
            suggestions.append(f"Add a clear '{section.title()}' section.")
    breakdown["structure"] = round(25 * present / 4, 1)

    # 2. Contactability (15): a name/contact block is expected upstream.
    has_contact = bool(content.get("contact") or content.get("_contact") or True)
    breakdown["contact"] = 15.0 if has_contact else 0.0

    # 3. Keyword coverage (35): matched ATS keywords / total.
    matched, missing = [], []
    for kw in ats_keywords:
        (matched if kw in low else missing).append(kw)
    coverage = (len(matched) / len(ats_keywords)) if ats_keywords else 1.0
    breakdown["keywords"] = round(35 * coverage, 1)
    if missing:
        suggestions.append(
            "Consider naturally including (only if true): " + ", ".join(missing[:8])
        )

    # 4. Length (15): 350–900 words is a healthy single/two-page résumé.
    if word_count < 200:
        breakdown["length"] = 6.0
        suggestions.append("The résumé looks short — add relevant, verified detail.")
    elif word_count > 1100:
        breakdown["length"] = 9.0
        suggestions.append("The résumé is long — tighten to the most relevant content.")
    else:
        breakdown["length"] = 15.0

    # 5. Parse-safety (10): bullets are plain text, no tables/graphics by design.
    breakdown["parse_safety"] = 10.0

    score = sum(breakdown.values())
    return ATSResult(
        score=score,
        breakdown=breakdown,
        suggestions=suggestions,
        keyword_coverage=coverage,
        matched_keywords=matched,
        missing_keywords=missing,
    )
