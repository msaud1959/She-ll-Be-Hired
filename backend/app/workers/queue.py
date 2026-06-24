"""RQ queue + worker bootstrap (ADR-0004).

Heavy steps (parsing, embedding, generation, rendering) are enqueued here so the
API stays responsive and work is retryable/idempotent. The job functions in
`app.workers.jobs` are thin wrappers over the same service functions the API uses,
so behaviour is identical whether run inline (dev) or via a worker (prod).

Run a worker:  rq worker -u $REDIS_URL shbh-default
"""

from __future__ import annotations

from functools import lru_cache

from redis import Redis
from rq import Queue

from app.core.config import settings

DEFAULT_QUEUE = "shbh-default"


@lru_cache(maxsize=1)
def get_redis() -> Redis:
    return Redis.from_url(settings.redis_url)


@lru_cache(maxsize=1)
def get_queue() -> Queue:
    return Queue(DEFAULT_QUEUE, connection=get_redis())
