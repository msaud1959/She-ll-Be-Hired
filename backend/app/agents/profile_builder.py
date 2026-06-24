"""Profile Builder agent — generates role-aware follow-up questions."""

from __future__ import annotations

from typing import Any

from app.agents.base import render, shared_rules
from app.agents.llm_client import get_llm

# Domain question banks for the offline stub (and as a quality floor online).
_DOMAIN_BANKS: dict[str, list[dict[str, Any]]] = {
    "business analyst": [
        {"type": "yes_no", "prompt": "Did you gather business requirements directly from stakeholders?"},
        {"type": "multiple_choice", "prompt": "Which did you produce?",
         "options": ["User stories", "Process maps", "Workflows", "Documentation"]},
        {"type": "multiple_choice", "prompt": "Which tools did you use?",
         "options": ["Jira", "Confluence", "SQL", "Excel", "Power BI"]},
        {"type": "metric", "prompt": "Roughly how much manual work did you reduce?", "unit": "%"},
        {"type": "metric", "prompt": "How many stakeholders/systems were involved?", "unit": "count"},
    ],
    "software developer": [
        {"type": "short_answer", "prompt": "Which languages, frameworks, and databases did you use most?"},
        {"type": "multiple_choice", "prompt": "What did you build?",
         "options": ["APIs", "Web apps", "Mobile apps", "Backend systems", "Dashboards"]},
        {"type": "yes_no", "prompt": "Did you improve performance or fix significant bugs?"},
        {"type": "metric", "prompt": "Roughly how many users/transactions did your work serve?", "unit": "count"},
        {"type": "short_answer", "prompt": "What was the business impact of your work?"},
    ],
    "_default": [
        {"type": "short_answer", "prompt": "What was your single biggest achievement in this role?"},
        {"type": "metric", "prompt": "Can you attach a number to that achievement?", "unit": "varies"},
        {"type": "multiple_choice", "prompt": "Which best describes your main responsibility?",
         "options": ["Delivery", "Analysis", "Leadership", "Operations", "Client-facing"]},
        {"type": "yes_no", "prompt": "Did you improve a process or reduce cost/time?"},
    ],
}


def _stub_questions(roles: list[str], k: int) -> dict[str, Any]:
    questions: list[dict[str, Any]] = []
    bank_keys = [r.lower() for r in roles] or ["_default"]
    idx = 0
    for rk in bank_keys:
        bank = next((_DOMAIN_BANKS[d] for d in _DOMAIN_BANKS if d in rk), _DOMAIN_BANKS["_default"])
        for q in bank:
            questions.append({
                "id": f"q{idx}",
                "target": f"role:{rk}",
                "type": q["type"],
                "prompt": q["prompt"],
                "options": q.get("options"),
                "unit": q.get("unit"),
                "expected_value": 90 - idx * 3,
            })
            idx += 1
            if len(questions) >= k:
                break
        if len(questions) >= k:
            break
    return {"questions": questions[:k], "estimated_minutes_remaining": max(0, 10 - len(questions))}


def next_questions(
    *, roles: list[str], known: dict[str, Any], gaps: list[str], k: int = 6
) -> dict[str, Any]:
    llm = get_llm()
    result = llm.complete_json(
        system=shared_rules(),
        user=render("profile_builder", roles=roles, known=known, gaps=gaps, k=k),
        tier="fast",
        stub=lambda: _stub_questions(roles, k),
    )
    return result.data or _stub_questions(roles, k)
