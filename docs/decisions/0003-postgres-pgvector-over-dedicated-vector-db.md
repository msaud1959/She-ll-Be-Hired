# ADR-0003 — Postgres + pgvector instead of a separate vector DB

**Status:** Accepted · **Date:** 2026-06-24

## Context
The spec is explicit: the **structured database is the source of truth**, and the
vector store is only for semantic search/relevance matching. We need both
relational integrity (jobs, tasks, metrics, credits, payments) and vector search
over evidence text.

## Decision
Use a single **PostgreSQL 16** instance with the **`pgvector`** extension.
Embeddings live in `vector(N)` columns (HNSW index, cosine) in an `embeddings`
table that points back to canonical rows by `(owner_type, owner_id)`. Retrieval
returns structured rows joined from vector hits.

## Alternatives considered
- **Pinecone / Weaviate / Qdrant (dedicated vector DB)** — excellent at scale,
  but: (a) a second datastore to operate, secure, and pay for; (b) risk of the
  vector store drifting from the source of truth; (c) cross-store transactions
  are awkward. Overkill for MVP corpus sizes (per-user, thousands of vectors).
- **In-process FAISS** — no persistence/ops story for a multi-tenant SaaS.

## Consequences
- ✅ One datastore: transactional consistency between facts and their embeddings;
  a single backup/security boundary; lower cost and ops load.
- ✅ Honours the "structured DB is canonical" rule by construction — vectors are
  literally foreign-keyed to the truth.
- ✅ pgvector + HNSW handles per-user corpora with ample headroom.
- ⚠️ If a single user's corpus or total scale ever outgrows pgvector, the
  `EmbeddingsIndex` is behind a repository interface, so a dedicated vector DB
  can be swapped in without touching agent or API code. **Revisit at scale.**
