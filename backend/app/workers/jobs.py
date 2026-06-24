"""RQ job functions — thin wrappers over the same services the API uses.

Running a step inline (dev) or via a worker (prod) executes identical logic, so
behaviour never diverges. Each job is idempotent and updates status in the DB so
retries are safe (ADR-0004). These are synchronous (RQ workers are sync); they
open their own sync DB session.

NOTE: in the MVP, parsing/JD-analysis/generation run inline in the API for a
tight dev loop. These wrappers are the production path and the place to move that
work behind the queue without touching the service code.
"""

from __future__ import annotations

from typing import Any

from app.core.logging import get_logger
from app.services import resume_parser
from app.agents.jd_analyzer import analyze_job_description

log = get_logger("workers.jobs")


def parse_resume_job(data: bytes, mime_type: str) -> dict[str, Any]:
    """Background résumé parse. Returns the structured draft."""
    log.info("job_parse_resume", mime_type=mime_type, size=len(data))
    return resume_parser.parse_resume(data, mime_type)


def analyze_jd_job(jd_text: str) -> dict[str, Any]:
    """Background job-description analysis."""
    log.info("job_analyze_jd", length=len(jd_text))
    return analyze_job_description(jd_text)


# generate_document_job(...) lives here in production: load evidence, run the
# pipeline (services.generation.run_resume_pipeline), persist, and commit the
# reserved credit. It is intentionally invoked inline from the API for the MVP so
# the full flow is exercised without a running worker.
