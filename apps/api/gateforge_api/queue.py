from __future__ import annotations

import json

from fastapi import BackgroundTasks

from .runner import execute_submission
from .settings import settings


QUEUE_NAME = "gateforge:submissions"


def enqueue_submission(submission_id: str, background_tasks: BackgroundTasks) -> None:
    if settings.queue_mode == "redis":
        import redis

        client = redis.Redis.from_url(settings.redis_url)
        client.lpush(QUEUE_NAME, json.dumps({"submission_id": submission_id}))
        return
    background_tasks.add_task(execute_submission, submission_id)


def pop_submission_blocking(timeout: int = 5) -> str | None:
    import redis

    client = redis.Redis.from_url(settings.redis_url)
    item = client.brpop(QUEUE_NAME, timeout=timeout)
    if item is None:
        return None
    _, payload = item
    return str(json.loads(payload)["submission_id"])
