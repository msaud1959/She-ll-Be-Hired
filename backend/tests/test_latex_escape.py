from app.services.latex_renderer import latex_escape, render_latex_source


def test_escapes_all_metacharacters():
    raw = r"R&D 100% $5 #1 a_b {x} ~ ^ \cmd"
    escaped = latex_escape(raw)
    # None of the dangerous raw metacharacters survive unescaped.
    assert "&" not in escaped.replace(r"\&", "")
    assert "%" not in escaped.replace(r"\%", "")
    assert "$" not in escaped.replace(r"\$", "")
    assert r"\textbackslash{}" in escaped  # backslash neutralised, not a command


def test_escape_handles_none_and_numbers():
    assert latex_escape(None) == ""
    assert latex_escape(42) == "42"


def test_injection_attempt_is_neutralised():
    # A user trying to inject a LaTeX command must not produce a live command.
    malicious = r"\input{/etc/passwd}"
    escaped = latex_escape(malicious)
    assert r"\input" not in escaped
    assert r"\textbackslash{}input" in escaped


def test_template_renders_with_escaped_values():
    ctx = {
        "name": "Ada & Co", "headline": "", "location": "Sydney", "email": "a@b.com",
        "phone": "100%", "links": {}, "summary": "Saved 30% via R&D",
        "skills": ["C#", "SQL"], "experience": [], "education": [], "projects": [],
        "certifications": [],
    }
    src = render_latex_source("classic.tex.j2", ctx)
    assert r"Ada \& Co" in src
    assert r"30\%" in src
    assert "\\documentclass" in src
