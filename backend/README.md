# She'll Be Hired — Backend (FastAPI)

The API, data model, AI agents, and services. Architecture rationale lives in
[`../docs/engineering/`](../docs/engineering/); this is the how-to-run.

## Layout

```
app/
├── main.py            FastAPI entrypoint
├── core/              config, security (JWT/argon2), db session, logging
├── models/            SQLAlchemy models — the career knowledge base + billing
├── schemas/           Pydantic request/response contracts
├── api/
│   ├── deps.py        auth + db dependencies
│   └── v1/            routers: auth, profile, jobs, generation, billing, system
├── agents/            AI agents + prompts/ + the shared llm_client
├── services/          resume_parser, jd_analyzer, matching, embeddings,
│                      latex_renderer, ats_checker, validation, evidence,
│                      generation (pipeline), credits, billing, storage
├── workers/           RQ queue + job wrappers
└── scripts/           seed.py (LaTeX templates)
alembic/               migrations (0001 = pgvector + full schema)
latex_templates/       *.tex.j2 ATS-friendly templates
tests/                 offline test suite (no network, no keys)
```

## Run it

With the full stack via Docker (recommended) — see the root [`Makefile`](../Makefile):

```bash
make up && make migrate && make seed
open http://localhost:8000/docs
```

Standalone (needs a Postgres with pgvector + Redis reachable per `.env`):

```bash
pip install -r requirements.txt
alembic upgrade head
python -m app.scripts.seed
uvicorn app.main:app --reload
rq worker -u $REDIS_URL shbh-default      # in another shell
```

## Tests (offline, deterministic)

```bash
pytest -q
```

The suite runs with **no network and no API keys**: `EMBEDDINGS_PROVIDER=fake`
gives deterministic vectors and the `llm_client` falls back to per-agent stubs
when `CLAUDE_API_KEY` is unset. It covers the LaTeX-escape safety, the
anti-fabrication validation gate, ATS scoring, matching/embeddings, the credit
ledger, and the full generation pipeline end-to-end.

## Going live with real AI

Set `CLAUDE_API_KEY` (agents switch from stubs to Claude), and
`EMBEDDINGS_PROVIDER=voyage` + `VOYAGE_API_KEY`. Nothing else changes — the
offline path and the live path share the same code.

## Key design guarantees

- **Anti-fabrication** is enforced in `services/validation.py` (deterministic) +
  `agents/evidence_validator.py` (semantic), not just in prompts. See
  [ADR-0007](../docs/decisions/0007-evidence-provenance-and-anti-fabrication.md).
- **Credits** use reserve-on-enqueue / commit-on-success (`services/credits.py`)
  so a failed render never charges the user. See
  [ADR-0008](../docs/decisions/0008-payments-stripe-credits.md).
- **LaTeX safety**: single-pass `latex_escape()` + Tectonic no-shell-escape. See
  [security-privacy.md](../docs/engineering/security-privacy.md#latex-injection).
