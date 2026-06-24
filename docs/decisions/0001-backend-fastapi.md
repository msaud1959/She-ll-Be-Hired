# ADR-0001 — FastAPI (Python) for the backend

**Status:** Accepted · **Date:** 2026-06-24

## Context
The backend is AI- and parsing-heavy: résumé extraction (PDF/DOCX), embeddings,
multi-agent LLM orchestration, and LaTeX rendering. The workload is I/O-bound
(network calls to model providers) with bursts of CPU work offloaded to workers.

## Decision
Use **FastAPI** on **Python 3.11** with async I/O, SQLAlchemy 2.0 (async),
Pydantic v2 for schemas, and RQ workers for heavy jobs.

## Alternatives considered
- **Node/NestJS** — great for the web tier, but the résumé-parsing, embeddings,
  and ML ecosystem is weaker; we'd end up calling out to Python anyway.
- **Django** — batteries-included but heavier; we don't need its admin/ORM
  opinionation and want native async for LLM concurrency.
- **Go** — excellent performance, but the AI/parsing library ecosystem is thin
  and would slow MVP velocity.

## Consequences
- ✅ Best-in-class libraries: `pdfplumber`/`python-docx` (parsing), Anthropic +
  Voyage SDKs, `pgvector` Python support.
- ✅ Pydantic gives us typed, validated structured-output contracts for agents.
- ✅ Auto-generated OpenAPI docs (`/docs`) keep the API contract honest.
- ⚠️ Python concurrency requires discipline (async DB driver `asyncpg`, no
  blocking calls in request path) — mitigated by pushing heavy work to workers.
