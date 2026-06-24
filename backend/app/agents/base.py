"""Prompt loading + the shared system preamble used by every agent."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

_PROMPTS_DIR = Path(__file__).parent / "prompts"


@lru_cache(maxsize=32)
def load_prompt(name: str) -> str:
    return (_PROMPTS_DIR / f"{name}.txt").read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def shared_rules() -> str:
    return load_prompt("_shared_rules")


def render(template_name: str, **kwargs: Any) -> str:
    """Format a prompt file. Values are JSON-encoded when not plain strings so
    structured context is unambiguous to the model."""
    template = load_prompt(template_name)
    safe: dict[str, str] = {}
    for k, v in kwargs.items():
        safe[k] = v if isinstance(v, str) else json.dumps(v, default=str, ensure_ascii=False)
    # Use a forgiving replace so stray braces in the template body don't break.
    out = template
    for k, v in safe.items():
        out = out.replace("{" + k + "}", v)
    return out
