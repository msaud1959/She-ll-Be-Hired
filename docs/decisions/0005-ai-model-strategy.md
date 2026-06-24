# ADR-0005 — Claude for writing, Voyage for embeddings, with model routing

**Status:** Accepted · **Date:** 2026-06-24

## Context
The product's quality bottleneck is **evidence-grounded writing** (résumés, cover
letters) and **judgement** (strategy, matching). It also needs embeddings for
semantic retrieval. Cost per generation must stay low to protect 80% gross margin
(business plan §6).

## Decision
- **Writing & reasoning agents → Claude** via the Anthropic SDK, behind a single
  `llm_client`. Route by task: a **fast** model (`CLAUDE_MODEL_FAST`) for
  extraction/utility steps, the **primary** model (`CLAUDE_MODEL_PRIMARY`) only for
  the final résumé/cover-letter writing where quality matters most.
- **Embeddings → a pluggable `EmbeddingsProvider`.** Default **Voyage AI**
  (Anthropic has no embeddings endpoint and recommends Voyage); `openai` and a
  deterministic `fake` provider (for offline dev/CI) are drop-in alternatives.
- **Prompt caching** of the static per-user knowledge base so repeated
  generations don't re-pay for those input tokens.

## Alternatives considered
- **Single premium model for everything** — simplest, but ~3–5× the token cost
  with no quality gain on extraction/utility steps.
- **Self-hosted open models** — controls cost but adds GPU ops, eval burden, and
  (today) a quality gap on the nuanced, voice-sensitive writing that is our
  differentiator. Reconsider once volume justifies a fine-tuned writer.
- **OpenAI for both writing and embeddings** — viable; we keep the provider
  abstraction so this remains swappable, but choose Claude as the primary writer.

## Consequences
- ✅ High-quality writing where it counts; cheap utility steps; cache savings.
- ✅ Provider-abstracted embeddings → no lock-in; offline tests via `fake`.
- ✅ Per-call cost metering persisted → real unit-economics visibility.
- ⚠️ Multi-model routing adds a little complexity; centralised in `llm_client`
  so agents stay simple. Model IDs are configuration, not code.
