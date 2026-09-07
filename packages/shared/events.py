from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable


EventListener = Callable[["PipelineEvent"], None]


@dataclass(frozen=True)
class PipelineEvent:
    ts: str
    stage: str
    level: str
    message: str
    status: str | None = None
    verdict: str | None = None


ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
TOKEN_RE = re.compile(r"(?i)(password|token|secret)=([^\s]+)")


def safe_log_line(text: str, run_root: Path | None = None) -> str:
    line = ANSI_RE.sub("", text).rstrip("\n")
    line = TOKEN_RE.sub(r"\1=<redacted>", line)
    if run_root is not None:
        try:
            line = line.replace(str(run_root.resolve()), "$RUN_DIR")
        except OSError:
            pass
    return line


class PipelineLogger:
    def __init__(self, run_root: str | Path, listener: EventListener | None = None) -> None:
        self.run_root = Path(run_root).resolve()
        self.listener = listener
        self.events_path = self.run_root / "events.jsonl"
        self.safe_events_path = self.run_root / "safe_events.jsonl"
        self.raw_log_dir = self.run_root / "raw_logs"
        self.safe_log_dir = self.run_root / "safe_logs"
        self.raw_log_dir.mkdir(parents=True, exist_ok=True)
        self.safe_log_dir.mkdir(parents=True, exist_ok=True)
        self.events_path.parent.mkdir(parents=True, exist_ok=True)

    def status(self, stage: str, message: str | None = None) -> None:
        self.log(stage, message or f"Stage started: {stage}", status=stage)

    def verdict(self, verdict: str, message: str | None = None) -> None:
        self.log("FINAL", message or f"Final verdict: {verdict}", status=verdict, verdict=verdict)

    def log(
        self,
        stage: str,
        message: str,
        *,
        level: str = "info",
        status: str | None = None,
        verdict: str | None = None,
    ) -> None:
        event = PipelineEvent(
            ts=datetime.now(timezone.utc).isoformat(),
            stage=stage,
            level=level,
            message=safe_log_line(message, self.run_root),
            status=status,
            verdict=verdict,
        )
        raw_event = asdict(event)
        self._append_json(self.events_path, raw_event)
        self._append_json(self.safe_events_path, raw_event)
        self._append_line(self.raw_log_dir / f"{stage}.log", message)
        self._append_line(self.safe_log_dir / f"{stage}.log", event.message)
        if self.listener:
            self.listener(event)

    @staticmethod
    def _append_json(path: Path, payload: dict[str, object]) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=True) + "\n")

    @staticmethod
    def _append_line(path: Path, line: str) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(line.rstrip("\n") + "\n")
