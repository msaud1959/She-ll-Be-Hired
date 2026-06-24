"""Evidence validation gate (ADR-0007) — the anti-fabrication backstop.

Runs between writing and rendering. Two layers:
  1. Deterministic: every bullet's evidence_ids must exist and be verified; every
     number in the text must trace to a metric value in the evidence.
  2. Semantic (optional, via the evidence_validator agent): per-sentence support
     check for claims that aren't numeric.

Unsupported numbers are hard failures (block render). Unsupported non-numeric
claims are flagged/stripped. The result tells the pipeline what to do.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# Matches integers, decimals, percentages, and figures like "1,200" or "30%".
_NUMBER_RE = re.compile(r"\b\d[\d,]*(?:\.\d+)?%?\b")


@dataclass
class ValidationIssue:
    severity: str  # "error" (blocks render) | "warning" (flag/strip)
    location: str
    text: str
    reason: str


@dataclass
class ValidationResult:
    ok: bool
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "issues": [
                {"severity": i.severity, "location": i.location, "text": i.text, "reason": i.reason}
                for i in self.issues
            ],
        }


def _numbers_in(text: str) -> set[str]:
    return {m.group().replace(",", "").rstrip("%") for m in _NUMBER_RE.finditer(text)}


def _evidence_numbers(evidence_index: dict[str, dict[str, Any]], evidence_ids: list[str]) -> set[str]:
    """All numeric values available across the referenced evidence (incl. metrics)."""
    nums: set[str] = set()
    for eid in evidence_ids:
        item = evidence_index.get(eid)
        if not item:
            continue
        for metric in item.get("metrics", []):
            val = str(metric.get("value", "")).replace(",", "").rstrip("%")
            if val:
                nums.add(val)
        # Numbers that already appear in the verified evidence text are allowed.
        nums |= _numbers_in(str(item.get("text", "")))
    return nums


def validate_resume_content(
    content: dict[str, Any], evidence_index: dict[str, dict[str, Any]]
) -> ValidationResult:
    """`evidence_index`: {evidence_id: {"text", "verified": bool, "metrics": [...]}}"""
    issues: list[ValidationIssue] = []

    def check_bullet(location: str, bullet: dict[str, Any]) -> None:
        text = str(bullet.get("text", ""))
        ids = bullet.get("evidence_ids") or []

        # (a) Must cite at least one evidence id.
        if not ids:
            issues.append(ValidationIssue("warning", location, text, "bullet cites no evidence"))

        # (b) Every cited id must exist and be verified.
        for eid in ids:
            item = evidence_index.get(eid)
            if item is None:
                issues.append(ValidationIssue("error", location, text, f"unknown evidence id {eid}"))
            elif not item.get("verified", False):
                issues.append(
                    ValidationIssue("error", location, text, f"evidence {eid} is not verified")
                )

        # (c) Every number must trace to the cited evidence.
        allowed = _evidence_numbers(evidence_index, ids)
        for num in _numbers_in(text):
            if num not in allowed:
                issues.append(
                    ValidationIssue(
                        "error", location, text, f"number '{num}' not supported by cited evidence"
                    )
                )

    for i, exp in enumerate(content.get("experience", [])):
        for j, bullet in enumerate(exp.get("bullets", [])):
            check_bullet(f"experience[{i}].bullets[{j}]", bullet)
    for i, proj in enumerate(content.get("projects", [])):
        for j, bullet in enumerate(proj.get("bullets", [])):
            check_bullet(f"projects[{i}].bullets[{j}]", bullet)

    ok = not any(i.severity == "error" for i in issues)
    return ValidationResult(ok=ok, issues=issues)
