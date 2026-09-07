from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from packages.shared.config import BoardDevice, ProblemConfig
from packages.shared.events import PipelineLogger
from packages.shared.security import contains_marker
from packages.shared.testcases import load_uart_tests, write_uart_tests_jsonl


class UartTimeout(Exception):
    pass


def run_uart_tests(
    *,
    mode: str,
    problem: ProblemConfig,
    device: BoardDevice,
    source_root: str | Path,
    run_root: str | Path,
    logger: PipelineLogger,
    timeout_seconds: int = 120,
) -> tuple[dict[str, object], Path]:
    run_path = Path(run_root)
    artifact_dir = run_path / "artifacts"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    result_path = artifact_dir / "uart_result.json"
    transcript_path = artifact_dir / "uart_transcript.jsonl"

    tests = load_uart_tests([problem.public_tests_path, problem.hidden_tests_path])
    if not tests:
        raise UartTimeout("no UART tests are configured")

    if mode == "dry-run":
        wrong_answer = contains_marker(source_root, "GATEFORGE_WRONG_ANSWER")
        force_timeout = contains_marker(source_root, "GATEFORGE_UART_TIMEOUT")
        cases: list[dict[str, object]] = []
        with transcript_path.open("w", encoding="utf-8") as transcript:
            for test in tests:
                logger.log("UART_TESTING", f"host -> device [{test.name}]: {test.send}")
                transcript.write(
                    json.dumps(
                        {"case": test.name, "direction": "host", "data": test.send},
                        ensure_ascii=True,
                    )
                    + "\n"
                )
                if force_timeout:
                    cases.append(
                        {
                            "name": test.name,
                            "passed": False,
                            "timeout": True,
                            "expected": test.expect,
                            "actual": None,
                        }
                    )
                    logger.log("UART_TESTING", f"timeout waiting for device response [{test.name}]", level="error")
                    continue
                actual = "bad-response" if wrong_answer else test.send
                transcript.write(
                    json.dumps(
                        {"case": test.name, "direction": "device", "data": actual},
                        ensure_ascii=True,
                    )
                    + "\n"
                )
                passed = actual == test.expect
                logger.log(
                    "UART_TESTING",
                    f"device -> host [{test.name}]: {actual} ({'pass' if passed else 'fail'})",
                    level="info" if passed else "error",
                )
                cases.append(
                    {
                        "name": test.name,
                        "passed": passed,
                        "timeout": False,
                        "expected": test.expect,
                        "actual": actual,
                    }
                )
        result = {
            "ok": all(bool(case["passed"]) for case in cases),
            "timeout": any(bool(case["timeout"]) for case in cases),
            "cases": cases,
            "mode": "dry-run",
        }
        result_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result, transcript_path

    combined_tests = artifact_dir / "combined_uart_tests.jsonl"
    write_uart_tests_jsonl(combined_tests, tests)
    script = Path("scripts/uart/uart_batch.py").resolve()
    command = [
        sys.executable,
        str(script),
        "--port",
        device.uart_port,
        "--baudrate",
        str(device.baudrate),
        "--tests",
        str(combined_tests),
        "--out",
        str(result_path),
        "--transcript",
        str(transcript_path),
        "--reset-wait",
        "1.0",
    ]

    logger.log("UART_TESTING", f"Starting UART batch tester on {device.uart_port}@{device.baudrate}")
    process = subprocess.run(command, capture_output=True, text=True, timeout=timeout_seconds)
    for line in process.stdout.splitlines():
        logger.log("UART_TESTING", line)
    for line in process.stderr.splitlines():
        logger.log("UART_TESTING", line, level="error")

    if result_path.exists():
        result = json.loads(result_path.read_text(encoding="utf-8"))
    else:
        result = {"ok": False, "timeout": process.returncode == 3, "cases": []}

    if process.returncode == 3 or result.get("timeout"):
        raise UartTimeout("UART testcase timed out")
    return result, transcript_path
