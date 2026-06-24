# ADR-0004 — Redis + RQ for background jobs

**Status:** Accepted · **Date:** 2026-06-24

## Context
Résumé parsing, embedding, multi-agent generation, and LaTeX compilation are slow
and/or CPU-heavy. They must not block the API, must be retryable, and must be
**idempotent** so a credit is only ever committed on success.

## Decision
Use **Redis** as broker + **RQ** (Redis Queue) for Python background workers.
Generation runs as a pipeline of steps with status persisted in Postgres; credits
are reserved on enqueue and committed on success.

## Alternatives considered
- **Celery** — more features (complex routing, beat scheduling) but heavier
  config and operational surface than the MVP needs. RQ is simpler and Python-native.
- **Cloud queues (SQS) + serverless** — fine at scale, but slower local dev loop
  and more infra to stand up for MVP.
- **FastAPI `BackgroundTasks`** — in-process only; dies with the worker, no
  retries, no visibility. Unacceptable for billable, long-running work.

## Consequences
- ✅ Simple, observable, Python-native; trivial local dev via docker-compose.
- ✅ Status + idempotency tracked in Postgres, so retries are safe.
- ⚠️ Redis is another moving part (already needed for caching/rate-limits, so
  marginal cost is low). If scheduling/routing needs grow, migrating RQ→Celery is
  contained because jobs are thin wrappers over service functions.
