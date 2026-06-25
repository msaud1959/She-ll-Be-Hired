# She'll Be Hired

**An AI career-application agent that turns a verified career history into tailored, evidence-based, ATS-friendly LaTeX résumés and cover letters — one strong application per job, not one generic résumé.**

> "She'll be right" → **"She'll Be Hired."** Built to get real people into real jobs.

---

## What this is

She'll Be Hired is not a résumé builder. It is a **career-application agent**. A user uploads their existing résumé once, answers ~10 minutes of smart follow-up questions, and the platform builds a **verified career knowledge base**. From then on, the user pastes any job description and the agent produces a targeted résumé, cover letter, LinkedIn summary, and recruiter message — selecting only the most relevant evidence and never fabricating experience.

The core defensible idea is the **knowledge base + matching engine**, not the document templates. Anyone can render LaTeX; the value is in choosing the *right* three of someone's six jobs for *this* role and backing each bullet with confirmed, quantified evidence.

## Repository map

| Path | What lives here |
|------|-----------------|
| [`docs/business/`](docs/business/) | Business plan, GTM, unit economics, pricing — the CEO's case for the company |
| [`docs/product/`](docs/product/PRD.md) | Product Requirements Document |
| [`docs/engineering/`](docs/engineering/) | Architecture, database schema, API design, AI agent specs + prompts, LaTeX pipeline, security & privacy |
| [`docs/decisions/`](docs/decisions/) | Architecture Decision Records (ADRs) — **the "ground" behind every technical choice** |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | MVP scope, milestones, and what is explicitly deferred |
| [`backend/`](backend/) | FastAPI service: models, API, services, AI agents, LaTeX rendering |
| [`frontend/`](frontend/) | Next.js (App Router) web client |
| [`infra/`](infra/) | Docker Compose, local dev stack, Postgres + pgvector, LaTeX image |

## Architecture at a glance

```
Next.js (web)  ──HTTPS──▶  FastAPI (API)  ──▶  PostgreSQL 16 + pgvector   (source of truth + vectors)
                                │
                                ├──▶  Redis + RQ workers   (parsing, embedding, generation, rendering)
                                ├──▶  Claude API           (the AI agents)
                                ├──▶  Embeddings provider   (Voyage AI, pluggable)
                                ├──▶  Object storage (S3)   (uploads + rendered PDFs)
                                ├──▶  Tectonic              (LaTeX → PDF, sandboxed)
                                └──▶  Stripe               (subscriptions + per-generation credits)
```

Every one of these choices is justified in [`docs/decisions/`](docs/decisions/). The headline calls:

- **Postgres + `pgvector` instead of a separate vector DB** — keeps the structured database as the single source of truth (a hard requirement of the spec) and avoids running a second datastore for an MVP. See [ADR-0003](docs/decisions/0003-postgres-pgvector-over-dedicated-vector-db.md).
- **Tectonic instead of a full TeX Live install** — reproducible, self-contained, fast cold start, sandboxable. See [ADR-0006](docs/decisions/0006-tectonic-for-latex-rendering.md).
- **Claude for the writing agents; Voyage for embeddings** — Claude is strongest for the evidence-grounded writing the product depends on; Anthropic has no embeddings endpoint, so embeddings are abstracted behind an interface. See [ADR-0005](docs/decisions/0005-ai-model-strategy.md).
- **"Evidence ID" provenance on every bullet** — the anti-fabrication guarantee is enforced in data, not just in prompts. See [ADR-0007](docs/decisions/0007-evidence-provenance-and-anti-fabrication.md).

## Quick start (local dev)

```bash
# 1. Bring up Postgres (pgvector), Redis, the API, a worker, and the LaTeX renderer
cp .env.example .env          # then fill in CLAUDE_API_KEY etc.
make up                       # docker compose up --build

# 2. Run database migrations + seed LaTeX templates
make migrate
make seed

# 3. API docs
open http://localhost:8000/docs

# 4. Frontend
cd frontend && npm install && npm run dev   # http://localhost:3000
```

Run the backend test suite:

```bash
make test
```

See [`docs/engineering/architecture.md`](docs/engineering/architecture.md) for the full developer setup, and [`backend/README.md`](backend/README.md) for backend-specific details.

## Status

This repository contains the **MVP foundation**: the full company/product/engineering documentation set, a runnable FastAPI backend (data model, API surface, core services, and AI-agent scaffolding), LaTeX templates, a Next.js client scaffold, and the local infrastructure to run it all. The [roadmap](docs/ROADMAP.md) tracks what is built versus deferred.

**Verified working** — 22 offline unit tests pass, and the full apply loop has been run end-to-end against a live Postgres 16 + pgvector database: register → upload & parse résumé → add & confirm evidence → analyse a job description → match & rank → generate an ATS-scored, evidence-validated application (credit reserve/commit) → conversational edit → anti-fabrication guard correctly flagging unverified additions instead of inventing them.

## Licensing & ownership

Proprietary. © She'll Be Hired. See [`LICENSE`](LICENSE).
