"""Matching & ranking engine (deterministic — ADR-0005, FR-MATCH).

Combines semantic similarity (embeddings/cosine) with transparent structured
boosts: exact skill/keyword overlap, recency, and seniority fit. No LLM, so the
ranking is cheap and reproducible. The DB-bound retrieval that feeds this lives in
the generation worker; the scoring math here is pure and unit-tested.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from app.services.embeddings import cosine_similarity

# Weights for the blended relevance score (sum ≈ 1.0).
W_SEMANTIC = 0.55
W_KEYWORD = 0.30
W_RECENCY = 0.15


@dataclass
class EvidenceCandidate:
    id: str
    text: str
    embedding: list[float]
    keywords: list[str]
    end_date: date | None = None
    extra: dict[str, Any] | None = None


def _keyword_overlap(candidate_keywords: list[str], job_keywords: list[str]) -> float:
    if not job_keywords:
        return 0.0
    cand = {k.lower() for k in candidate_keywords}
    job = {k.lower() for k in job_keywords}
    if not job:
        return 0.0
    return len(cand & job) / len(job)


def _recency_score(end_date: date | None, today: date | None = None) -> float:
    """1.0 for current/very recent, decaying to ~0 after ~10 years."""
    if end_date is None:
        return 1.0  # treat as current
    today = today or date.today()
    years = max(0.0, (today - end_date).days / 365.25)
    return max(0.0, 1.0 - years / 10.0)


def score_candidate(
    candidate: EvidenceCandidate,
    job_embedding: list[float],
    job_keywords: list[str],
    today: date | None = None,
) -> float:
    semantic = max(0.0, cosine_similarity(candidate.embedding, job_embedding))
    keyword = _keyword_overlap(candidate.keywords, job_keywords)
    recency = _recency_score(candidate.end_date, today)
    return round(W_SEMANTIC * semantic + W_KEYWORD * keyword + W_RECENCY * recency, 4)


def rank_candidates(
    candidates: list[EvidenceCandidate],
    job_embedding: list[float],
    job_keywords: list[str],
    today: date | None = None,
) -> list[dict[str, Any]]:
    """Return candidates with scores, highest first."""
    scored = [
        {
            "id": c.id,
            "text": c.text,
            "score": score_candidate(c, job_embedding, job_keywords, today),
            **(c.extra or {}),
        }
        for c in candidates
    ]
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored
