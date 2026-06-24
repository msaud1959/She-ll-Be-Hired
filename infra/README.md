# Infrastructure

Local development stack. Production mirrors these with managed equivalents.

| Service | Image | Prod equivalent | Purpose |
|---------|-------|-----------------|---------|
| `db` | `pgvector/pgvector:pg16` | Managed Postgres (AU region) + pgvector | Source of truth + vector index ([ADR-0003](../docs/decisions/0003-postgres-pgvector-over-dedicated-vector-db.md)) |
| `redis` | `redis:7-alpine` | Managed Redis | Job queue ([ADR-0004](../docs/decisions/0004-redis-rq-job-queue.md)) |
| `minio` | `minio/minio` | Amazon S3 (ap-southeast-2) | Uploads + rendered PDFs |
| `api` | built from `backend/` | Containers behind a load balancer | FastAPI app |
| `worker` | built from `backend/` | Autoscaled worker pool | RQ worker + Tectonic rendering |

## Usage

From the repo root:

```bash
cp .env.example .env       # fill in keys (works offline with EMBEDDINGS_PROVIDER=fake)
make up                    # build + start everything
make migrate               # alembic upgrade head (creates pgvector + schema)
make seed                  # load LaTeX templates
```

- API docs: http://localhost:8000/docs
- MinIO console: http://localhost:9001 (minioadmin / minioadmin)

The MinIO bucket named by `S3_BUCKET` must be created once (via the console or
`mc`) before S3 storage is used; for the simplest path, `STORAGE_PROVIDER=local`
needs no bucket.

## Notes

- The `api` and `worker` images both include **Tectonic**, so
  `LATEX_RENDER_MODE=subprocess` renders PDFs inside the worker. A dedicated
  renderer container can be split out later for `LATEX_RENDER_MODE=service`
  (see [latex-pipeline.md](../docs/engineering/latex-pipeline.md)).
- Secrets come from `.env` (git-ignored). Never commit real credentials.
