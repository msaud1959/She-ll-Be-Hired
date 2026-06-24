"""Chat Editor agent — applies a conversational edit to a document."""

from __future__ import annotations

from typing import Any

from app.agents.base import render, shared_rules
from app.agents.llm_client import get_llm


def _stub_edit(document: dict[str, Any], instruction: str) -> dict[str, Any]:
    """Deterministic offline edits for the common, safe instructions."""
    doc = dict(document)
    low = instruction.lower()
    change = "applied edit"
    template_change = None
    new_info = False
    new_info_prompt = None

    if "shorter" in low and isinstance(doc.get("summary"), str):
        doc["summary"] = doc["summary"].split(".")[0].strip() + "."
        change = "shortened the summary"
    elif "one page" in low or "fit one page" in low:
        doc["_target_length_pages"] = 1
        # Keep only the top 3 experiences as a simple fit heuristic.
        if isinstance(doc.get("experience"), list):
            doc["experience"] = doc["experience"][:3]
        change = "trimmed to fit one page"
    elif low.startswith("remove") or "remove this job" in low:
        if isinstance(doc.get("experience"), list) and doc["experience"]:
            removed = doc["experience"].pop()
            change = f"removed {removed.get('role_title', 'a role')}"
    elif "template" in low:
        template_change = "modern_compact"
        change = "switched template"
    elif low.startswith("add"):
        # We never fabricate; flag for user confirmation instead.
        new_info = True
        new_info_prompt = (
            f"You asked to '{instruction}'. I can only add verified evidence. "
            "Would you like to add this to your profile so I can include it?"
        )
        change = "requested new info (pending confirmation)"

    return {
        "updated_document": doc,
        "change_summary": change,
        "template_change": template_change,
        "new_info_detected": new_info,
        "new_info_prompt": new_info_prompt,
    }


def apply_edit(
    *, document: dict[str, Any], evidence: dict[str, Any], instruction: str
) -> dict[str, Any]:
    llm = get_llm()
    # Route by edit size: a heavy rewrite gets the primary model.
    tier = "primary" if any(w in instruction.lower() for w in ("rewrite", "natural", "confident", "tone")) else "fast"
    result = llm.complete_json(
        system=shared_rules(),
        user=render("chat_editor", document=document, evidence=evidence, instruction=instruction),
        tier=tier,
        stub=lambda: _stub_edit(document, instruction),
    )
    return result.data or _stub_edit(document, instruction)
