from app.services.validation import validate_resume_content

EVIDENCE = {
    "e1": {"text": "Led migration of billing system", "verified": True,
           "metrics": [{"value": "30", "unit": "%"}]},
    "e2": {"text": "Mentored two junior engineers", "verified": True, "metrics": []},
    "e3": {"text": "Unverified claim", "verified": False, "metrics": []},
}


def test_supported_content_passes():
    content = {"experience": [{"bullets": [
        {"text": "Reduced processing time by 30%", "evidence_ids": ["e1"]},
        {"text": "Mentored junior engineers", "evidence_ids": ["e2"]},
    ]}]}
    result = validate_resume_content(content, EVIDENCE)
    assert result.ok
    assert not result.errors


def test_unsupported_number_is_blocked():
    content = {"experience": [{"bullets": [
        {"text": "Reduced costs by 80%", "evidence_ids": ["e1"]},  # 80 not in evidence
    ]}]}
    result = validate_resume_content(content, EVIDENCE)
    assert not result.ok
    assert any("80" in i.reason for i in result.errors)


def test_unknown_evidence_id_is_error():
    content = {"experience": [{"bullets": [
        {"text": "Did a thing", "evidence_ids": ["does-not-exist"]},
    ]}]}
    result = validate_resume_content(content, EVIDENCE)
    assert not result.ok


def test_unverified_evidence_is_rejected():
    content = {"experience": [{"bullets": [
        {"text": "Made an unverified claim", "evidence_ids": ["e3"]},
    ]}]}
    result = validate_resume_content(content, EVIDENCE)
    assert not result.ok


def test_missing_evidence_is_warning_not_error():
    content = {"experience": [{"bullets": [
        {"text": "A bullet with no citation", "evidence_ids": []},
    ]}]}
    result = validate_resume_content(content, EVIDENCE)
    assert result.ok  # warning only, doesn't block render
    assert any(i.severity == "warning" for i in result.issues)
