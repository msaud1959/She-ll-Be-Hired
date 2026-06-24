"""LaTeX rendering: structured content → .tex (Jinja2) → PDF (Tectonic).

Security-critical: `latex_escape()` neutralises every LaTeX metacharacter so user
content can never inject commands or break compilation, and Tectonic runs with no
shell-escape in a sandboxed worker (see docs/engineering/latex-pipeline.md and
security-privacy.md). Jinja2 uses non-default delimiters so they don't collide
with LaTeX's own braces and percent signs.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger("services.latex")

# Single-pass character map. A per-character map is essential: a multi-pass
# replace would re-process the braces in replacements like \textbackslash{},
# corrupting them. Mapping each source character once avoids that entirely.
_LATEX_MAP = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def latex_escape(value: Any) -> str:
    """Make any value safe to interpolate into a LaTeX document.

    Neutralises every LaTeX metacharacter in a single pass so user content can
    never inject commands or break compilation (security-critical).
    """
    if value is None:
        return ""
    return "".join(_LATEX_MAP.get(ch, ch) for ch in str(value))


class LatexRenderError(RuntimeError):
    def __init__(self, message: str, log_tail: str = "") -> None:
        super().__init__(message)
        self.log_tail = log_tail


def _jinja_env(templates_dir: Path) -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        block_start_string="<%",
        block_end_string="%>",
        variable_start_string="<<",
        variable_end_string=">>",
        comment_start_string="<#",
        comment_end_string="#>",
        trim_blocks=True,
        lstrip_blocks=True,
        autoescape=False,
        undefined=StrictUndefined,
    )
    env.filters["latex"] = latex_escape
    return env


def render_latex_source(template_file: str, context: dict[str, Any]) -> str:
    """Render a .tex.j2 template to LaTeX source string."""
    templates_dir = Path(settings.latex_templates_dir)
    env = _jinja_env(templates_dir)
    template = env.get_template(template_file)
    return template.render(**context)


def compile_pdf(latex_source: str) -> bytes:
    """Compile LaTeX source to PDF bytes using Tectonic (no shell-escape)."""
    if shutil.which("tectonic") is None:
        raise LatexRenderError(
            "tectonic is not installed in this environment; run via the renderer "
            "container or install tectonic to produce PDFs."
        )
    with tempfile.TemporaryDirectory(prefix="shbh-latex-") as tmp:
        tmp_path = Path(tmp)
        tex_file = tmp_path / "main.tex"
        tex_file.write_text(latex_source, encoding="utf-8")
        try:
            proc = subprocess.run(
                ["tectonic", "--outdir", str(tmp_path), "--chatter", "minimal", str(tex_file)],
                capture_output=True,
                timeout=settings.latex_render_timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise LatexRenderError("LaTeX compilation timed out") from exc

        pdf_file = tmp_path / "main.pdf"
        if proc.returncode != 0 or not pdf_file.exists():
            tail = (proc.stderr or b"").decode(errors="replace")[-2000:]
            log.warning("latex_compile_failed", returncode=proc.returncode)
            raise LatexRenderError("LaTeX compilation failed", log_tail=tail)
        return pdf_file.read_bytes()


def render_pdf(template_file: str, context: dict[str, Any]) -> tuple[str, bytes]:
    """Convenience: template + context → (latex_source, pdf_bytes)."""
    source = render_latex_source(template_file, context)
    return source, compile_pdf(source)
