from app.services.ats_checker import check_ats

CONTENT = {
    "summary": "Backend engineer focused on reliable Python services.",
    "skills": ["Python", "PostgreSQL", "AWS", "Docker"],
    "experience": [
        {"role_title": "Backend Engineer", "company": "Acme",
         "bullets": [{"text": "Built Python APIs on PostgreSQL deployed to AWS"}]}
    ],
    "education": [{"qualification": "BSc Computer Science"}],
}


def test_score_in_range_and_keyword_coverage():
    result = check_ats(CONTENT, ats_keywords=["python", "postgresql", "aws", "kubernetes"])
    assert 0 <= result.score <= 100
    assert "kubernetes" in result.missing_keywords
    assert "python" in result.matched_keywords
    assert 0.0 <= result.keyword_coverage <= 1.0


def test_missing_sections_lower_structure_score():
    thin = {"summary": "x"}
    result = check_ats(thin, ats_keywords=[])
    assert result.breakdown["structure"] < 25
    assert any("section" in s.lower() for s in result.suggestions)


def test_full_keyword_match_scores_high():
    result = check_ats(CONTENT, ats_keywords=["python", "postgresql", "aws"])
    assert result.keyword_coverage == 1.0
    assert result.breakdown["keywords"] == 35.0
