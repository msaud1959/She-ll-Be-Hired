"""Single Claude entry point for every agent.

Responsibilities (ADR-0005):
- Model routing: a `fast` tier for utility steps, a `primary` tier for the
  quality-critical writing.
- Structured-output helper (`complete_json`) with robust parsing.
- Prompt caching of the static system/knowledge-base prefix.
- Per-call token + cost metering.
- A deterministic OFFLINE fallback: when no CLAUDE_API_KEY is set, each agent
  supplies a `stub` so the full pipeline — and the test suite — runs with no
  network and no keys. This is what makes the system runnable in dev/CI.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger("agents.llm")

# Indicative AUD per-1M-token prices for cost metering. Real prices come from
# billing config; these keep unit-economics telemetry meaningful in dev.
_PRICE_PER_MTOK = {
    "primary": {"input": 22.5, "output": 112.5},
    "fast": {"input": 1.5, "output": 7.5},
}


@dataclass
class LLMResult:
    text: str
    data: dict[str, Any] | None = None
    model: str = ""
    tier: str = "fast"
    input_tokens: int = 0
    output_tokens: int = 0
    cost_aud: float = 0.0
    offline: bool = False
    meta: dict[str, Any] = field(default_factory=dict)


def _estimate_cost(tier: str, input_tokens: int, output_tokens: int) -> float:
    p = _PRICE_PER_MTOK.get(tier, _PRICE_PER_MTOK["fast"])
    return round(
        (input_tokens / 1_000_000) * p["input"] + (output_tokens / 1_000_000) * p["output"],
        6,
    )


def _extract_json(text: str) -> dict[str, Any] | None:
    """Best-effort: parse the first JSON object/array in a model response."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Strip ```json fences then grab the outermost braces/brackets.
    fenced = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    for opener, closer in (("{", "}"), ("[", "]")):
        start, end = fenced.find(opener), fenced.rfind(closer)
        if start != -1 and end > start:
            try:
                parsed = json.loads(fenced[start : end + 1])
                return parsed if isinstance(parsed, dict) else {"items": parsed}
            except json.JSONDecodeError:
                continue
    return None


class LLMClient:
    def __init__(self) -> None:
        self._client = None
        if not settings.ai_offline:
            try:
                import anthropic

                self._client = anthropic.Anthropic(api_key=settings.claude_api_key)
            except Exception as exc:  # pragma: no cover - import/credential guard
                log.warning("anthropic_init_failed", error=str(exc))
                self._client = None

    def _model_for(self, tier: str) -> str:
        return (
            settings.claude_model_primary if tier == "primary" else settings.claude_model_fast
        )

    def complete(
        self,
        *,
        system: str,
        user: str,
        tier: str = "fast",
        max_tokens: int | None = None,
        cache_system: bool = True,
        stub: Callable[[], str] | None = None,
    ) -> LLMResult:
        """Free-text completion. `stub` provides the offline response."""
        if self._client is None:
            text = stub() if stub else ""
            return LLMResult(text=text, model="offline-stub", tier=tier, offline=True)

        system_blocks: list[dict[str, Any]] = [{"type": "text", "text": system}]
        if cache_system:
            system_blocks[0]["cache_control"] = {"type": "ephemeral"}

        resp = self._client.messages.create(
            model=self._model_for(tier),
            max_tokens=max_tokens or settings.claude_max_tokens,
            system=system_blocks,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text")
        in_tok = getattr(resp.usage, "input_tokens", 0)
        out_tok = getattr(resp.usage, "output_tokens", 0)
        cost = _estimate_cost(tier, in_tok, out_tok)
        log.info(
            "llm_call",
            tier=tier,
            model=self._model_for(tier),
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_aud=cost,
        )
        return LLMResult(
            text=text,
            model=self._model_for(tier),
            tier=tier,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_aud=cost,
        )

    def complete_json(
        self,
        *,
        system: str,
        user: str,
        tier: str = "fast",
        max_tokens: int | None = None,
        cache_system: bool = True,
        stub: Callable[[], dict[str, Any]] | None = None,
    ) -> LLMResult:
        """Structured completion. Offline: returns `stub()` directly."""
        if self._client is None:
            data = stub() if stub else {}
            return LLMResult(
                text=json.dumps(data), data=data, model="offline-stub", tier=tier, offline=True
            )

        guarded_user = (
            user + "\n\nRespond with valid JSON only. No prose, no code fences."
        )
        result = self.complete(
            system=system,
            user=guarded_user,
            tier=tier,
            max_tokens=max_tokens,
            cache_system=cache_system,
        )
        result.data = _extract_json(result.text)
        if result.data is None:
            log.warning("llm_json_parse_failed", preview=result.text[:200])
        return result


_llm_singleton: LLMClient | None = None


def get_llm() -> LLMClient:
    global _llm_singleton
    if _llm_singleton is None:
        _llm_singleton = LLMClient()
    return _llm_singleton
