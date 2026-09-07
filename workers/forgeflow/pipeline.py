from __future__ import annotations

import json
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

from packages.shared.config import BoardProfile, ProblemConfig, load_board_profile, load_problem_config
from packages.shared.events import EventListener, PipelineLogger
from packages.shared.security import SecurityReject, collect_hdl_sources, validate_and_extract_zip
from packages.shared.statuses import Stage, Verdict
from workers.boardrunner.programmer import ProgrammingError, program_bitstream, reset_board
from workers.boardrunner.scheduler import BoardLeaseManager, BoardUnavailable
from workers.boardrunner.uart import UartTimeout, run_uart_tests
from workers.forgeflow.vivado import VivadoBuildError, run_vivado_build


@dataclass(frozen=True)
class PipelineOptions:
    submission: Path
    problem_dir: Path
    board_dir: Path
    mode: str
    storage_root: Path = Path("storage/submissions")
    submission_id: str | None = None


@dataclass(frozen=True)
class PipelineResult:
    submission_id: str
    verdict: str
    run_root: Path
    artifacts: list[dict[str, object]]
    failed_stage: str | None = None
    message: str | None = None


def _artifact(
    artifact_id: str,
    label: str,
    path: str | Path,
    *,
    kind: str,
    downloadable: bool = True,
) -> dict[str, object]:
    return {
        "id": artifact_id,
        "label": label,
        "path": str(Path(path).resolve()),
        "kind": kind,
        "downloadable": downloadable,
    }


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")


def run_pipeline(options: PipelineOptions, listener: EventListener | None = None) -> PipelineResult:
    if options.mode not in {"dry-run", "real"}:
        raise ValueError("mode must be 'dry-run' or 'real'")

    submission_id = options.submission_id or f"cli-{uuid.uuid4().hex[:12]}"
    run_root = (options.storage_root / submission_id).resolve()
    if run_root.exists():
        shutil.rmtree(run_root)
    (run_root / "artifacts").mkdir(parents=True, exist_ok=True)
    logger = PipelineLogger(run_root, listener)
    artifacts: list[dict[str, object]] = []
    failed_stage: str | None = None
    message: str | None = None
    verdict = Verdict.INTERNAL_ERROR.value

    board: BoardProfile | None = None
    problem: ProblemConfig | None = None

    logger.status(Stage.QUEUED.value, "Submission queued")
    try:
        logger.status(Stage.VALIDATING.value)
        board = load_board_profile(options.board_dir)
        problem = load_problem_config(options.problem_dir)
        source_archive = run_root / "artifacts" / "source_archive.zip"
        shutil.copyfile(options.submission, source_archive)
        artifacts.append(_artifact("source-archive", "Source archive", source_archive, kind="source"))
        source_root = run_root / "source"
        extracted = validate_and_extract_zip(
            options.submission,
            source_root,
            allowed_extensions=problem.allowed_extensions,
            max_file_bytes=problem.max_file_bytes,
            max_archive_bytes=problem.max_archive_bytes,
        )
        sources = collect_hdl_sources(source_root)
        logger.log("VALIDATING", f"Accepted {len(extracted)} file(s), {len(sources)} HDL source file(s)")
        logger.log("VALIDATING", "Rejected user Tcl/XDC/shell files by policy")

        logger.status(Stage.SIM_OR_LINT.value)
        logger.log("SIM_OR_LINT", "Stage 0 lint hook: package policy and source discovery completed")

        bitstream_path, vivado_log_path = run_vivado_build(
            mode=options.mode,
            board=board,
            problem=problem,
            sources=sources,
            source_root=source_root,
            run_root=run_root,
            logger=logger,
        )
        artifacts.append(_artifact("vivado-log", "Vivado log", vivado_log_path, kind="log"))
        artifacts.append(
            _artifact(
                "bitstream",
                "Bitstream",
                bitstream_path,
                kind="bitstream",
                downloadable=bool(problem.artifact_policy.get("allow_bitstream_download", False)),
            )
        )

        logger.status(Stage.WAITING_FOR_BOARD.value)
        lease_manager = BoardLeaseManager(run_root.parent / "_board_leases")
        lease = lease_manager.acquire_any(board.devices, owner=submission_id, wait_timeout_seconds=5.0)
        device = lease.device
        logger.log("WAITING_FOR_BOARD", f"Acquired board lease: {device.id}")
        try:
            logger.status(Stage.PROGRAMMING.value)
            programming_log = program_bitstream(
                mode=options.mode,
                board=board,
                device=device,
                bitstream_path=bitstream_path,
                run_root=run_root,
                logger=logger,
            )
            artifacts.append(_artifact("programming-log", "Programming log", programming_log, kind="log"))
            reset_board(mode=options.mode, device=device, logger=logger)

            logger.status(Stage.UART_TESTING.value)
            uart_result, transcript_path = run_uart_tests(
                mode=options.mode,
                problem=problem,
                device=device,
                source_root=source_root,
                run_root=run_root,
                logger=logger,
            )
            artifacts.append(_artifact("uart-transcript", "UART transcript", transcript_path, kind="transcript"))
            artifacts.append(
                _artifact("uart-result", "UART structured result", run_root / "artifacts" / "uart_result.json", kind="json")
            )
        finally:
            lease_manager.release(lease)
            logger.log("WAITING_FOR_BOARD", f"Released board lease: {device.id}")

        logger.status(Stage.GRADING.value)
        if uart_result.get("timeout"):
            verdict = Verdict.UART_TIMEOUT.value
            failed_stage = Stage.UART_TESTING.value
            message = "UART testcase timed out"
            logger.log("GRADING", message, level="error")
        elif uart_result.get("ok"):
            verdict = Verdict.ACCEPTED.value
            logger.log("GRADING", "All UART testcases passed")
        else:
            verdict = Verdict.WRONG_ANSWER.value
            failed_stage = Stage.UART_TESTING.value
            message = "At least one UART testcase produced the wrong response"
            logger.log("GRADING", message, level="error")

    except SecurityReject as exc:
        verdict = Verdict.SECURITY_REJECTED.value
        failed_stage = Stage.VALIDATING.value
        message = str(exc)
        logger.log(failed_stage, message, level="error")
    except VivadoBuildError as exc:
        verdict = Verdict.BUILD_ERROR.value
        failed_stage = Stage.BITSTREAM.value
        message = str(exc)
        logger.log(failed_stage, message, level="error")
    except BoardUnavailable as exc:
        verdict = Verdict.HARDWARE_ERROR.value
        failed_stage = Stage.WAITING_FOR_BOARD.value
        message = str(exc)
        logger.log(failed_stage, message, level="error")
    except ProgrammingError as exc:
        verdict = Verdict.PROGRAMMING_ERROR.value
        failed_stage = Stage.PROGRAMMING.value
        message = str(exc)
        logger.log(failed_stage, message, level="error")
    except UartTimeout as exc:
        verdict = Verdict.UART_TIMEOUT.value
        failed_stage = Stage.UART_TESTING.value
        message = str(exc)
        logger.log(failed_stage, message, level="error")
    except Exception as exc:
        verdict = Verdict.INTERNAL_ERROR.value
        failed_stage = failed_stage or "INTERNAL"
        message = f"{type(exc).__name__}: {exc}"
        logger.log(failed_stage, message, level="error")

    artifacts_path = run_root / "artifacts.json"
    _write_json(artifacts_path, artifacts)
    result = PipelineResult(
        submission_id=submission_id,
        verdict=verdict,
        run_root=run_root,
        artifacts=artifacts,
        failed_stage=failed_stage,
        message=message,
    )
    _write_json(
        run_root / "result.json",
        {
            "submission_id": result.submission_id,
            "verdict": result.verdict,
            "failed_stage": result.failed_stage,
            "message": result.message,
            "artifacts": artifacts,
            "board": board.id if board else None,
            "problem": problem.id if problem else None,
        },
    )
    logger.verdict(verdict)
    return result
