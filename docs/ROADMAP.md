# Roadmap — She'll Be Hired

_Owner: CEO + Engineering · Last updated: 2026-06-24_

Milestones map to the business OKRs ([business-plan.md §10](business/business-plan.md))
and the PRD scope. Status legend: ✅ done · 🟡 in progress · ⬜ planned.

---

## M0 — Foundation (this repository)
The runnable skeleton everything else hangs off.

- ✅ Company + product + engineering documentation set
- ✅ ADRs for every major decision
- ✅ Repo structure, Docker Compose stack, Makefile, `.env.example`
- ✅ Database schema (SQLAlchemy models) for all spec entities + pgvector
- ✅ FastAPI app skeleton: config, security, DB session, API routers
- ✅ Core services: resume parser, JD analyzer, matching, LaTeX renderer, ATS checker (with offline-capable stubs)
- ✅ AI agent scaffolding: `llm_client` (with deterministic offline fallback), agent prompts, evidence-validation gate
- ✅ LaTeX templates (classic, modern compact, graduate)
- ✅ Pluggable embeddings provider (Voyage / OpenAI / fake) + pgvector index
- ✅ Credit ledger (reserve/commit) + Stripe scaffolding
- ✅ Career knowledge-base endpoints incl. evidence confirm (verified evidence)
- ✅ Next.js client scaffold + typed API client
- ✅ Test suite running offline (fake AI providers) — 22 passing
- ✅ **End-to-end verified on live Postgres 16 + pgvector**: register → upload &
  parse résumé → add & confirm evidence → analyse JD → match → generate
  (ATS-scored, credit reserve/commit) → chat edit → anti-fabrication guard
  flagging unverified additions instead of inventing them

## M1 — Core loop, end-to-end (OKR O1: prove the loop)
Make one user able to go upload → knowledge base → JD → tailored résumé + cover letter → edit → download, for real.

- ⬜ Wire real Claude calls behind the agents (keys via env) and validate output contracts
- ⬜ Real PDF/DOCX extraction quality pass on a corpus of sample résumés
- ⬜ Onboarding questionnaire UI (chat) with ~10-min completion target
- ⬜ Generation status streaming (SSE) + PDF preview in the client
- ⬜ Chat editing applied to live documents with version history UI
- ⬜ Internal ATS score surfaced with actionable fixes
- ⬜ Seed + enable 3 templates; template picker with preview

**Exit:** 1,000 knowledge bases built; ≥40% generate ≥1 application; ≥25% week-4 retention.

## M2 — Monetise (OKR O2: convert)
- ⬜ Stripe Checkout (subscription + credit pack) live; customer portal
- ⬜ Credit gating + upsell at zero balance
- ⬜ Webhook reconciliation hardening + billing tests
- ⬜ Cost metering dashboard (COGS/generation by step)
- ⬜ Free trial limits (knowledge base + 3 generations, free-tier PDF footer)

**Exit:** ≥6% free→paid; A$20 ARPU on Pro; <A$0.30 COGS/generation.

## M3 — Distribute (OKR O3: distribution)
- ⬜ Chrome extension: one-click "tailor for this ad" on Seek / LinkedIn / Indeed (client-side page read; no scraping)
- ⬜ SEO landing pages ("ATS-friendly résumé for <role>")
- ⬜ LinkedIn optimisation surface (About, headline, bio) — backend already generates these
- ⬜ Recruiter-message + email-application UI

**Exit:** extension shipped; ≥30% of generations originate from it.

## M4 — Depth & retention (post-PMF)
- ⬜ Voice questionnaire (provider STT vs native speech — open question in PRD)
- ⬜ Job-tracking dashboard + application history
- ⬜ Company-specific cover-letter research
- ⬜ Interview preparation
- ⬜ Résumé performance analytics
- ⬜ Remaining templates (technical, business, academic) enabled
- ⬜ International expansion (UK/US/CA), merchant-of-record evaluation (ADR-0008)

---

## Explicitly deferred (and why)
- **Separate vector DB** — pgvector is sufficient until proven otherwise ([ADR-0003](decisions/0003-postgres-pgvector-over-dedicated-vector-db.md)).
- **Self-hosted models** — quality gap on the writing differentiator; revisit at volume ([ADR-0005](decisions/0005-ai-model-strategy.md)).
- **Celery** — RQ is enough for MVP job needs ([ADR-0004](decisions/0004-redis-rq-job-queue.md)).
