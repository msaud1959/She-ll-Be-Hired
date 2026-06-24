# Technical Architecture — She'll Be Hired

_Owner: Engineering · Last updated: 2026-06-24_

This document describes the system design. Each major technology choice has a
corresponding Architecture Decision Record in [`../decisions/`](../decisions/) — the
"ground" the founder asked every decision to stand on.

---

## 1. System context

```
                         ┌────────────────────────────────────────────────┐
                         │                  Browser / SPA                  │
                         │              Next.js (App Router)               │
                         └───────────────┬────────────────────────────────┘
                                         │ HTTPS / JSON (JWT)
                                         ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                              FastAPI application                               │
│                                                                                │
│  api/        services/            agents/             core/                    │
│  routers ──▶ resume_parser   ──▶  llm_client  ──▶ Claude API                   │
│             jd_analyzer            profile_builder    config / security / db    │
│             matching               jd_analysis                                  │
│             latex_renderer         resume_strategy                              │
│             ats_checker            resume_writer                                │
│             storage                cover_letter                                 │
│             embeddings ──▶ Voyage  chat_editor                                  │
└───────┬───────────────┬───────────────┬───────────────┬───────────────────────┘
        │               │               │               │
        ▼               ▼               ▼               ▼
  PostgreSQL 16    Redis + RQ      Object store     Stripe
  + pgvector       (job queue)     (S3 / MinIO)     (billing)
  (truth + vectors)  workers       uploads + PDFs
                       │
                       ▼
                  Tectonic (LaTeX → PDF, sandboxed)
```

## 2. Components

### 2.1 Frontend — Next.js (App Router, TypeScript, Tailwind)
- SPA + server components for the marketing/landing surface and the app shell.
- Talks only to the FastAPI `/api/v1` surface. No direct DB or LLM access.
- Streams chat (SSE) for the questionnaire and the editing assistant.
- Rationale: [ADR-0002](../decisions/0002-frontend-nextjs.md).

### 2.2 Backend — FastAPI (Python 3.11, async)
- Python is where the AI/ML, parsing, and embeddings ecosystems live (pdfplumber, python-docx, the Anthropic + Voyage SDKs). Async FastAPI gives high I/O concurrency for an LLM-bound workload.
- Layered: **api → services → agents/models**. Routers are thin; business logic lives in `services/` and `agents/`.
- Rationale: [ADR-0001](../decisions/0001-backend-fastapi.md).

### 2.3 Database — PostgreSQL 16 + `pgvector`
- **Single datastore** holds both the structured career knowledge base (source of truth) and the embeddings (`vector` columns with HNSW indexes). This directly honours the spec's rule: *structured DB is canonical; vectors are an index over it.*
- Rationale: [ADR-0003](../decisions/0003-postgres-pgvector-over-dedicated-vector-db.md). Schema: [database-schema.md](database-schema.md).

### 2.4 Background workers — Redis + RQ
- CPU/latency-heavy steps (résumé parsing, embedding, multi-agent generation, LaTeX rendering) run as enqueued jobs so the API stays responsive and work is **resumable** and **idempotent**.
- A failed render or generation **never** consumes a credit (credits are committed only on success).
- Rationale: [ADR-0004](../decisions/0004-redis-rq-job-queue.md).

### 2.5 AI agents — Claude (writing/reasoning) + Voyage (embeddings)
- A single `llm_client` wraps the Anthropic SDK with: model routing (premium model only for final writing), prompt caching of the static knowledge base, structured-output (tool/JSON) calls, and per-call cost metering.
- Embeddings are behind an `EmbeddingsProvider` interface (Voyage default; `fake` deterministic provider for local/CI).
- Rationale: [ADR-0005](../decisions/0005-ai-model-strategy.md). Agent specs + prompts: [ai-agents.md](ai-agents.md).

### 2.6 LaTeX rendering — Tectonic
- Generated content is mapped into a selected `.tex` template (Jinja2 with LaTeX-safe delimiters) and compiled by **Tectonic** to PDF in a sandboxed worker. Self-contained, reproducible, no system TeX Live sprawl.
- Rationale: [ADR-0006](../decisions/0006-tectonic-for-latex-rendering.md). Pipeline: [latex-pipeline.md](latex-pipeline.md).

### 2.7 Object storage — S3-compatible (MinIO locally)
- Original uploads and rendered PDFs live in object storage, referenced by key from the DB. Presigned URLs for download. No binaries in Postgres.

### 2.8 Payments — Stripe
- Subscriptions + one-off credit purchases; webhooks reconcile credit grants idempotently. See [api-design.md](api-design.md#payments).

## 3. The generation pipeline (request → PDF)

```
POST /generations  (job_description_id, template, output_types)
   │  guard: credits available?  (reserve, don't yet commit)
   ▼
[enqueue generation job]
   1. JD analysis          → job_descriptions row (cached if already analysed)
   2. Matching & ranking   → retrieve+rank evidence (pgvector + structured boosts)
   3. Résumé strategy      → strategy JSON (include/shorten/cut, keywords)
   4. Résumé writing       → sections, each bullet tagged with evidence_ids
   5. Evidence validation  → reject/flag any unsupported claim   ← anti-fabrication gate
   6. LaTeX render         → PDF in object storage
   7. ATS check            → score + suggestions
   8. Commit credit, persist generated_document + document_version
   ▼
Client polls/streams status → preview + download
```

Steps 1–3 are reasoning; 4 is the only premium-model call; 5 is a deterministic + LLM cross-check; 6–7 are mechanical. This ordering is what keeps COGS low (see business plan §6).

## 4. Data flow & the "two stores, one truth" rule

1. Parser/agents propose facts → written to structured tables as **unconfirmed**.
2. User confirms → row marked `verified`, and (for free-text evidence) an embedding is created in the matching `*_embeddings`/`embeddings` vector store.
3. Retrieval always returns **structured rows** (joined from vector hits by ID). The model writes from structured evidence, never from raw vector text alone. This guarantees the structured DB stays canonical.

## 5. Environments & deployment

- **Local**: `infra/docker-compose.yml` — Postgres+pgvector, Redis, MinIO, API, worker, renderer, (frontend run via `npm`).
- **Production target**: containers on a managed platform (e.g. AWS ap-southeast-2 for AU residency): API + workers autoscaled, managed Postgres with pgvector, managed Redis, S3, CloudFront for the SPA, Stripe webhooks behind a verified endpoint. CI builds/test/lint on each PR.
- 12-factor config via environment variables (`.env.example` documents them all).

## 6. Cross-cutting concerns

- **Security/Privacy**: [security-privacy.md](security-privacy.md) — authn/z, encryption, data residency, retention, export/delete, prompt-injection handling for pasted job ads.
- **Observability**: structured JSON logs with request IDs; per-agent token + cost metering persisted for unit-economics tracking; health/readiness endpoints.
- **Testing**: pytest for services/agents (LLM + embeddings stubbed via the `fake` providers so tests are deterministic and offline).

## 7. Local developer setup

```bash
cp .env.example .env            # set CLAUDE_API_KEY; EMBEDDINGS_PROVIDER=fake works offline
make up                         # build + run the stack
make migrate                    # alembic upgrade head
make seed                       # load LaTeX templates + reference data
make test                       # pytest (uses fake AI providers — no network)
```

The backend is deliberately runnable **without** real AI keys for development: set
`EMBEDDINGS_PROVIDER=fake` and the LLM client falls back to a deterministic stub
when `CLAUDE_API_KEY` is unset, so the full pipeline and tests run offline.
