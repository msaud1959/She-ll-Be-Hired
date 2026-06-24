"""Seed reference data: the LaTeX templates registry.

Idempotent — safe to run repeatedly. Run via `make seed` or
`python -m app.scripts.seed`.
"""

from __future__ import annotations

import asyncio

from sqlalchemy import select

from app.core.db import SessionLocal
from app.core.logging import configure_logging, get_logger
from app.models.job import LatexTemplate

log = get_logger("seed")

# Mirrors docs/engineering/latex-pipeline.md. MVP enables the first three.
TEMPLATES = [
    {
        "key": "classic", "name": "Classic Professional", "category": "classic",
        "description": "General-purpose, experienced professionals.",
        "file_path": "classic.tex.j2", "is_active": True,
    },
    {
        "key": "modern_compact", "name": "Modern Compact", "category": "modern",
        "description": "Dense single-page layout for mid-career applicants.",
        "file_path": "modern_compact.tex.j2", "is_active": True,
    },
    {
        "key": "graduate", "name": "Graduate", "category": "graduate",
        "description": "Education and projects forward, for students/new grads.",
        "file_path": "graduate.tex.j2", "is_active": True,
    },
    {
        "key": "technical", "name": "Technical / IT", "category": "technical",
        "description": "Skills matrix and projects forward, for engineers.",
        "file_path": "classic.tex.j2", "is_active": False,
    },
    {
        "key": "business", "name": "Business / Project", "category": "business",
        "description": "Impact and stakeholder language, for BA/PM roles.",
        "file_path": "classic.tex.j2", "is_active": False,
    },
    {
        "key": "academic", "name": "Academic / Research", "category": "academic",
        "description": "Research and publications forward.",
        "file_path": "classic.tex.j2", "is_active": False,
    },
]


async def seed_templates() -> None:
    async with SessionLocal() as db:
        for spec in TEMPLATES:
            existing = (
                await db.execute(select(LatexTemplate).where(LatexTemplate.key == spec["key"]))
            ).scalar_one_or_none()
            if existing:
                existing.name = spec["name"]
                existing.category = spec["category"]
                existing.description = spec["description"]
                existing.file_path = spec["file_path"]
                existing.is_active = spec["is_active"]
            else:
                db.add(LatexTemplate(**spec))
        await db.commit()
        log.info("seeded_templates", count=len(TEMPLATES))


async def main() -> None:
    configure_logging()
    await seed_templates()


if __name__ == "__main__":
    asyncio.run(main())
