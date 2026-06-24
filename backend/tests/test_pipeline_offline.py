"""End-to-end pipeline test, fully offline (stub agents, no render).

Proves the orchestration holds together and — critically — that the offline
writer's output passes the anti-fabrication validation gate.
"""

from app.agents.jd_analyzer import analyze_job_description
from app.services.generation import run_resume_pipeline

JD = """Backend Engineer
- Build and maintain Python APIs
- Work with PostgreSQL and AWS
- Improve performance and reliability
Required: Python, SQL, AWS. Preferred: Docker, Kubernetes.
"""


def _bundle():
    return {
        "ranked_experiences": [
            {
                "id": "exp1", "role_title": "Backend Engineer", "company": "Acme",
                "location": "Sydney", "dates": "2021 – Present", "score": 0.82,
                "evidence_items": [
                    {"id": "exp1", "text": "Built and maintained Python APIs on PostgreSQL"}
                ],
            }
        ],
        "ranked_projects": [],
        "evidence_index": {
            "exp1": {"text": "Built and maintained Python APIs on PostgreSQL",
                     "verified": True, "metrics": []}
        },
        "education": [],
        "certifications": [],
    }


def test_jd_analysis_offline_extracts_tools():
    analysis = analyze_job_description(JD)
    assert "python" in analysis["tools"]
    assert "aws" in analysis["tools"]
    assert analysis["title"]


def test_full_pipeline_offline_produces_valid_content():
    analysis = analyze_job_description(JD)
    bundle = _bundle()
    result = run_resume_pipeline(
        job_analysis=analysis,
        evidence_bundle=bundle,
        evidence_index=bundle["evidence_index"],
        applicant={"full_name": "Test User", "links": {}},
        template_file="classic.tex.j2",
        company="Acme",
        include_cover_letter=True,
        render=False,  # tectonic not required for this test
    )
    # The generated content passed the anti-fabrication gate.
    assert result.validation["ok"] is True
    # Strategy and ATS were produced.
    assert result.strategy
    assert 0 <= result.ats["score"] <= 100
    # Cover letter exists and references nothing fabricated.
    assert result.cover_letter is not None
    assert "plain_text" in result.cover_letter
    # Every experience bullet cites evidence.
    for exp in result.content["experience"]:
        for bullet in exp["bullets"]:
            assert bullet["evidence_ids"]
