# ADR-0007 — Evidence-provenance architecture for anti-fabrication

**Status:** Accepted · **Date:** 2026-06-24

## Context
The single biggest risk to the product is the AI inventing experience or metrics.
"Do not fabricate" is a spec rule and a trust/reputation issue — a hallucinated
achievement on a real person's résumé is a serious harm. Prompts alone are not a
sufficient guarantee.

## Decision
Make truthfulness **architectural**, not just instructional:

1. **Verification status on every fact.** Career-evidence rows carry
   `verification_status ∈ {unconfirmed, verified, rejected}` and a `source`. Only
   `verified` rows are eligible for generation.
2. **Metrics are structured.** Numbers live in a `metrics` table, not free text.
   A generated number must map to a real `metrics` value.
3. **Evidence IDs on every claim.** The Résumé Writer must attach `evidence_ids`
   to each bullet; output is JSON, not prose-first.
4. **A validation gate** runs between writing and rendering: deterministic checks
   (referenced ids exist + are verified; numbers trace to metrics) plus a
   fast-model per-sentence cross-check. Unsupported claims are stripped/flagged;
   unsupported numbers block the render.

## Alternatives considered
- **Prompt-only ("don't make things up")** — necessary but not sufficient; LLMs
  still drift. Rejected as the sole control.
- **Post-hoc human review** — doesn't scale and defeats the speed value prop.

## Consequences
- ✅ The guarantee holds even when a prompt is imperfect — the data model and the
  gate are the backstop. This is a genuine, hard-to-copy trust moat.
- ✅ Clear UI affordance: unverified facts are visibly excluded until confirmed.
- ⚠️ More onboarding friction (users must confirm facts) and more engineering in
  the writer's structured-output contract. Accepted: trust is the product.
