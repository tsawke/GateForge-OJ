from __future__ import annotations

import asyncio
import json
import os
import zipfile
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from packages.shared.config import load_board_profile, load_problem_config
from packages.shared.security import BLOCKED_EXTENSIONS, SecurityReject
from packages.shared.statuses import PIPELINE_STAGES, TERMINAL_STATUSES

from .catalog import (
    get_problem_dir,
    list_problem_dirs,
    load_tests_for_admin,
    problem_bootstrap,
    problem_summary,
    read_source_files,
    read_uart_result,
    write_tests_for_admin,
)
from .database import Artifact, Submission, get_db, init_db, new_id
from .models import BuildJob, HardwareJob
from .queue import enqueue_submission
from .runner import submission_result_from_disk
from .schemas import EditorSubmissionRequest, ProblemTestsIn, SubmissionOut
from .settings import settings


app = FastAPI(title="GateForge OJ Stage 0 API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


def _storage_uploads_dir() -> Path:
    path = settings.storage_root / "uploads"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _safe_editor_path(path: str, allowed_extensions: set[str]) -> str:
    normalized = path.replace("\\", "/").strip("/")
    if not normalized or normalized.startswith("../") or "/../" in f"/{normalized}/":
        raise SecurityReject(f"unsafe editor path: {path}")
    suffix = Path(normalized).suffix.lower()
    if suffix in BLOCKED_EXTENSIONS or suffix not in allowed_extensions:
        raise SecurityReject(f"file extension is not allowed: {path}")
    return normalized


def _create_submission_record(
    db: Session,
    *,
    source_archive: Path,
    mode: str,
    problem_id: str,
) -> Submission:
    if mode not in {"dry-run", "real"}:
        raise HTTPException(status_code=400, detail="mode must be dry-run or real")
    submission_id = new_id("sub")
    run_path = settings.storage_root / "submissions" / submission_id
    submission = Submission(
        id=submission_id,
        user_id="demo-student",
        problem_id=problem_id,
        mode=mode,
        status="QUEUED",
        source_archive_path=str(source_archive.resolve()),
        storage_path=str(run_path.resolve()),
    )
    db.add(submission)
    db.add(BuildJob(id=new_id("build"), submission_id=submission_id, status="QUEUED", trace_id=submission_id))
    db.add(
        HardwareJob(id=new_id("hw"), submission_id=submission_id, status="QUEUED", trace_id=submission_id)
    )
    db.commit()
    return submission


def _read_events(run_root: Path) -> list[dict[str, object]]:
    path = run_root / "safe_events.jsonl"
    if not path.exists():
        return []
    events: list[dict[str, object]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            events.append(json.loads(line))
    return events


def _read_transcript(run_root: Path) -> list[dict[str, object]]:
    path = run_root / "artifacts" / "uart_transcript.jsonl"
    if not path.exists():
        return []
    rows: list[dict[str, object]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _artifact_url(submission_id: str, artifact_key: str, downloadable: bool) -> str | None:
    if not downloadable:
        return None
    return f"/api/submissions/{submission_id}/artifacts/{artifact_key}"


def _submission_payload(db: Session, submission: Submission) -> dict[str, object]:
    run_root = Path(submission.storage_path)
    artifacts = db.scalars(select(Artifact).where(Artifact.submission_id == submission.id)).all()
    result = submission_result_from_disk(submission.storage_path)
    return {
        "id": submission.id,
        "problem_id": submission.problem_id,
        "mode": submission.mode,
        "status": submission.status,
        "verdict": submission.verdict,
        "score": submission.score,
        "created_at": submission.created_at,
        "updated_at": submission.updated_at,
        "logs": _read_events(run_root),
        "artifacts": [
            {
                "id": item.artifact_key,
                "label": item.label,
                "kind": item.kind,
                "downloadable": item.downloadable,
                "url": _artifact_url(submission.id, item.artifact_key, item.downloadable),
            }
            for item in artifacts
        ],
        "uart_transcript": _read_transcript(run_root),
        "result": result,
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/bootstrap")
def bootstrap() -> dict[str, object]:
    payload = problem_bootstrap(settings.problem_dir)
    payload.update(
        {
            "problems": [problem_summary(path) for path in list_problem_dirs()],
            "stages": PIPELINE_STAGES,
            "terminal_statuses": TERMINAL_STATUSES,
        }
    )
    return payload


@app.get("/api/problems")
def problems() -> dict[str, object]:
    return {"problems": [problem_summary(path) for path in list_problem_dirs()]}


@app.get("/api/problems/{problem_id}/bootstrap")
def problem_detail(problem_id: str) -> dict[str, object]:
    payload = problem_bootstrap(get_problem_dir(problem_id))
    payload.update(
        {
            "problems": [problem_summary(path) for path in list_problem_dirs()],
            "stages": PIPELINE_STAGES,
            "terminal_statuses": TERMINAL_STATUSES,
        }
    )
    return payload


@app.post("/api/submissions/upload", response_model=SubmissionOut)
async def upload_submission(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    mode: str = Form("dry-run"),
    problem_id: str | None = Form(None),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="submission must be a zip file")
    archive_path = _storage_uploads_dir() / f"{new_id('upload')}.zip"
    content = await file.read()
    problem = load_problem_config(get_problem_dir(problem_id))
    if len(content) > problem.max_archive_bytes:
        raise HTTPException(status_code=413, detail="archive exceeds maximum size")
    archive_path.write_bytes(content)
    submission = _create_submission_record(
        db, source_archive=archive_path, mode=mode, problem_id=problem.id
    )
    enqueue_submission(submission.id, background_tasks)
    return _submission_payload(db, submission)


@app.post("/api/submissions/editor", response_model=SubmissionOut)
def submit_editor(
    payload: EditorSubmissionRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    problem = load_problem_config(get_problem_dir(payload.problem_id))
    archive_path = _storage_uploads_dir() / f"{new_id('editor')}.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for item in payload.files:
            safe_path = _safe_editor_path(item.path, problem.allowed_extensions)
            archive.writestr(safe_path, item.content)
    submission = _create_submission_record(db, source_archive=archive_path, mode=payload.mode, problem_id=problem.id)
    enqueue_submission(submission.id, background_tasks)
    return _submission_payload(db, submission)


@app.get("/api/admin/submissions")
def admin_submissions(db: Session = Depends(get_db)) -> dict[str, object]:
    submissions = db.scalars(select(Submission).order_by(Submission.created_at.desc())).all()
    items = []
    for submission in submissions:
        run_root = Path(submission.storage_path)
        artifacts = db.scalars(select(Artifact).where(Artifact.submission_id == submission.id)).all()
        items.append(
            {
                "id": submission.id,
                "problem_id": submission.problem_id,
                "mode": submission.mode,
                "status": submission.status,
                "verdict": submission.verdict,
                "score": submission.score,
                "created_at": submission.created_at,
                "updated_at": submission.updated_at,
                "log_count": len(_read_events(run_root)),
                "artifact_count": len(artifacts),
                "storage_path": submission.storage_path,
            }
        )
    return {"submissions": items}


@app.get("/api/admin/submissions/{submission_id}")
def admin_submission_detail(submission_id: str, db: Session = Depends(get_db)) -> dict[str, object]:
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="submission not found")
    payload = _submission_payload(db, submission)
    run_root = Path(submission.storage_path)
    payload.update(
        {
            "source_files": read_source_files(run_root / "source"),
            "uart_result": read_uart_result(run_root),
            "storage_path": submission.storage_path,
            "source_archive_path": submission.source_archive_path,
        }
    )
    return payload


@app.get("/api/admin/problems/{problem_id}/tests")
def admin_problem_tests(problem_id: str) -> dict[str, object]:
    problem = load_problem_config(get_problem_dir(problem_id))
    return load_tests_for_admin(problem)


@app.put("/api/admin/problems/{problem_id}/tests")
def update_problem_tests(problem_id: str, payload: ProblemTestsIn) -> dict[str, object]:
    problem = load_problem_config(get_problem_dir(problem_id))
    write_tests_for_admin(
        problem,
        [test.model_dump() for test in payload.public_tests],
        [test.model_dump() for test in payload.hidden_tests],
    )
    return load_tests_for_admin(problem)


@app.get("/api/submissions/{submission_id}", response_model=SubmissionOut)
def get_submission(submission_id: str, db: Session = Depends(get_db)) -> dict[str, object]:
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="submission not found")
    return _submission_payload(db, submission)


@app.get("/api/submissions/{submission_id}/artifacts/{artifact_key}")
def download_artifact(submission_id: str, artifact_key: str, db: Session = Depends(get_db)) -> FileResponse:
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="submission not found")
    artifact = db.scalar(
        select(Artifact).where(Artifact.submission_id == submission_id, Artifact.artifact_key == artifact_key)
    )
    if artifact is None:
        raise HTTPException(status_code=404, detail="artifact not found")
    if not artifact.downloadable:
        raise HTTPException(status_code=403, detail="artifact is not downloadable")
    artifact_path = Path(artifact.path).resolve()
    run_root = Path(submission.storage_path).resolve()
    try:
        artifact_path.relative_to(run_root)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail="artifact path is outside submission storage") from exc
    if not artifact_path.exists():
        raise HTTPException(status_code=404, detail="artifact file missing")
    return FileResponse(path=artifact_path, filename=os.path.basename(artifact_path))


@app.get("/api/submissions/{submission_id}/events")
async def stream_events(submission_id: str, db: Session = Depends(get_db)) -> StreamingResponse:
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="submission not found")
    event_path = Path(submission.storage_path) / "safe_events.jsonl"

    async def generator():
        position = 0
        while True:
            if event_path.exists():
                with event_path.open("r", encoding="utf-8") as handle:
                    handle.seek(position)
                    chunk = handle.read()
                    position = handle.tell()
                for line in chunk.splitlines():
                    if line.strip():
                        yield f"data: {line}\n\n"
            with SessionLocalForStream() as stream_db:
                current = stream_db.get(Submission, submission_id)
                terminal = current is None or current.status in TERMINAL_STATUSES
            if terminal:
                yield "event: done\ndata: {}\n\n"
                break
            await asyncio.sleep(0.7)

    return StreamingResponse(generator(), media_type="text/event-stream")


class SessionLocalForStream:
    def __enter__(self) -> Session:
        from .database import SessionLocal

        self.db = SessionLocal()
        return self.db

    def __exit__(self, exc_type, exc, tb) -> None:
        self.db.close()
