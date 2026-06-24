from datetime import date

from app.services.embeddings import FakeEmbeddings, cosine_similarity
from app.services.matching import EvidenceCandidate, rank_candidates


def test_fake_embeddings_are_deterministic_and_unit_norm():
    e = FakeEmbeddings(64)
    v1 = e.embed(["python sql aws"])[0]
    v2 = e.embed(["python sql aws"])[0]
    assert v1 == v2  # same text → same vector
    assert abs(sum(x * x for x in v1) - 1.0) < 1e-6  # unit norm


def test_similar_text_scores_higher_than_unrelated():
    e = FakeEmbeddings(128)
    job = e.embed(["python backend api postgres"])[0]
    related = e.embed(["built python backend apis on postgres"])[0]
    unrelated = e.embed(["graphic design illustration branding"])[0]
    assert cosine_similarity(job, related) > cosine_similarity(job, unrelated)


def test_ranking_orders_by_blended_score():
    e = FakeEmbeddings(128)
    job_vec = e.embed(["python backend api"])[0]
    candidates = [
        EvidenceCandidate(
            id="a", text="python backend api work", embedding=e.embed(["python backend api work"])[0],
            keywords=["python", "api"], end_date=None,
        ),
        EvidenceCandidate(
            id="b", text="retail cashier", embedding=e.embed(["retail cashier"])[0],
            keywords=["retail"], end_date=date(2015, 1, 1),
        ),
    ]
    ranked = rank_candidates(candidates, job_vec, ["python", "api", "backend"])
    assert ranked[0]["id"] == "a"
    assert ranked[0]["score"] >= ranked[1]["score"]
