"""Evidence Validator agent — the LLM half of the anti-fabrication gate.

The deterministic half (referenced ids exist + are verified; numbers trace to
metrics) lives in app/services/validation.py. This agent adds a per-sentence
semantic cross-check. Offline stub marks everything supported, which is safe
because the offline writer only emits text drawn directly from evidence.
"""

from __future__ import annotations

from typing import Any

from app.agents.base import render, shared_rules
from app.agents.llm_client import get_llm


def cross_check_sentences(
    *, evidence: dict[str, Any], sentences: list[str]
) -> list[dict[str, Any]]:
    llm = get_llm()
    result = llm.complete_json(
        system=shared_rules(),
        user=render("evidence_validator", evidence=evidence, sentences=sentences),
        tier="fast",
        stub=lambda: {
            "results": [
                {"index": i, "verdict": "supported", "reason": "stub", "offending_text": ""}
                for i in range(len(sentences))
            ]
        },
    )
    return (result.data or {}).get("results", [])
