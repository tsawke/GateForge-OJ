from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class EditorFile(BaseModel):
    path: str
    content: str = Field(max_length=2_000_000)


class EditorSubmissionRequest(BaseModel):
    files: list[EditorFile]
    mode: str = "dry-run"
    problem_id: str | None = None


class UartTestcaseIn(BaseModel):
    name: str
    send: str
    expect: str
    timeout_ms: int = 1000
    retries: int = 0


class ProblemTestsIn(BaseModel):
    public_tests: list[UartTestcaseIn]
    hidden_tests: list[UartTestcaseIn]


class ArtifactOut(BaseModel):
    id: str
    label: str
    kind: str
    downloadable: bool
    url: str | None = None


class LogEventOut(BaseModel):
    ts: str
    stage: str
    level: str
    message: str
    status: str | None = None
    verdict: str | None = None


class UartTranscriptOut(BaseModel):
    case: str
    direction: str
    data: str


class SubmissionOut(BaseModel):
    id: str
    problem_id: str
    mode: str
    status: str
    verdict: str | None
    score: int
    created_at: datetime
    updated_at: datetime
    logs: list[LogEventOut]
    artifacts: list[ArtifactOut]
    uart_transcript: list[UartTranscriptOut]
    result: dict[str, Any] | None
