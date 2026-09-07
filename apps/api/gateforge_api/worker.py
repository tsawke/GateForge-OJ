from __future__ import annotations

import time

from .database import init_db
from .queue import pop_submission_blocking
from .runner import execute_submission


def main() -> int:
    init_db()
    print("GateForge Redis worker started")
    while True:
        submission_id = pop_submission_blocking(timeout=5)
        if submission_id is None:
            time.sleep(0.25)
            continue
        print(f"running submission {submission_id}")
        execute_submission(submission_id)


if __name__ == "__main__":
    raise SystemExit(main())
