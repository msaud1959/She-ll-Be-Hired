# Architecture Decision Records (ADRs)

Every significant technical decision is recorded here with its **context**,
the **decision**, the **alternatives considered**, and the **consequences** —
so each choice stands on stated ground and can be revisited deliberately.

Format: lightweight [MADR](https://adr.github.io/madr/). Status of a superseded
ADR is updated in place with a pointer to its replacement.

| ADR | Decision | Status |
|-----|----------|--------|
| [0001](0001-backend-fastapi.md) | FastAPI (Python) for the backend | Accepted |
| [0002](0002-frontend-nextjs.md) | Next.js (App Router) for the web client | Accepted |
| [0003](0003-postgres-pgvector-over-dedicated-vector-db.md) | Postgres + pgvector instead of a separate vector DB | Accepted |
| [0004](0004-redis-rq-job-queue.md) | Redis + RQ for background jobs | Accepted |
| [0005](0005-ai-model-strategy.md) | Claude for writing, Voyage for embeddings, with routing | Accepted |
| [0006](0006-tectonic-for-latex-rendering.md) | Tectonic for LaTeX → PDF | Accepted |
| [0007](0007-evidence-provenance-and-anti-fabrication.md) | Evidence-provenance architecture for anti-fabrication | Accepted |
| [0008](0008-payments-stripe-credits.md) | Stripe + reserve/commit credit ledger | Accepted |
