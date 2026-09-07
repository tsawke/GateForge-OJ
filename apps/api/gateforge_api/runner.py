from __future__ import annotations

import json

from sqlalchemy import delete, select

from packages.shared.events import PipelineEvent
from packages.shared.statuses import TERMINAL_STATUSES
from workers.forgeflow.pipeline import PipelineOptions, run_pipeline

from .catalog import get_problem_dir
from .database import SessionLocal, new_id
from .models import Artifact, Submission, VerdictRecord
from .settings import settings


def _listener(submission_id: str):
    def handle(event: PipelineEvent) -> None:
        if not event.status:
            return
        with SessionLocal() as db:
            submission = db.get(Submission, submission_id)
            if submission is None:
                return
            submission.status = event.status
            if event.status in TERMINAL_STATUSES:
                submission.verdict = event.status
                submission.score = 100 if event.status == "ACCEPTED" else 0
            db.commit()

    return handle


def execute_submission(submission_id: str) -> None:
    with SessionLocal() as db:
        submission = db.get(Submission, submission_id)
        if submission is None:
            return
        submission.status = "QUEUED"
        db.commit()
        source_archive = submission.source_archive_path
        mode = submission.mode

    result = run_pipeline(
        PipelineOptions(
            submission=settings.storage_root.joinpath(source_archive)
            if not source_archive.startswith(("/", "\\")) and ":" not in source_archive[:3]
            else __import__("pathlib").Path(source_archive),
            problem_dir=get_problem_dir(submission.problem_id),
            board_dir=settings.board_dir,
            mode=mode,
            storage_root=settings.storage_root / "submissions",
            submission_id=submission_id,
        ),
        listener=_listener(submission_id),
    )

    with SessionLocal() as db:
        submission = db.get(Submission, submission_id)
        if submission is None:
            return
        submission.status = result.verdict
        submission.verdict = result.verdict
        submission.score = 100 if result.verdict == "ACCEPTED" else 0
        submission.storage_path = str(result.run_root)
        db.execute(delete(Artifact).where(Artifact.submission_id == submission_id))
        for item in result.artifacts:
            db.add(
                Artifact(
                    id=new_id("artifact"),
                    submission_id=submission_id,
                    artifact_key=str(item["id"]),
                    label=str(item["label"]),
                    path=str(item["path"]),
                    kind=str(item["kind"]),
                    downloadable=bool(item["downloadable"]),
                )
            )
        db.add(
            VerdictRecord(
                id=new_id("verdict"),
                submission_id=submission_id,
                verdict=result.verdict,
                score=submission.score,
                message=result.message,
            )
        )
        db.commit()


def submission_result_from_disk(storage_path: str) -> dict[str, object] | None:
    result_path = __import__("pathlib").Path(storage_path) / "result.json"
    if not result_path.exists():
        return None
    return json.loads(result_path.read_text(encoding="utf-8"))
