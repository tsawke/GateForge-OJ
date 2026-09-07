from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from packages.shared.config import ProblemConfig, load_board_profile, load_problem_config
from packages.shared.testcases import UartTestcase, load_uart_tests, write_uart_tests_jsonl
from packages.shared.yaml_loader import load_yaml_or_json

from .settings import settings


def problems_root() -> Path:
    return settings.problem_dir.parent


def list_problem_dirs() -> list[Path]:
    root = problems_root()
    dirs = [path for path in root.iterdir() if path.is_dir() and (path / "problem.yaml").exists()]
    return sorted(dirs, key=lambda path: path.name)


def get_problem_dir(problem_id: str | None = None) -> Path:
    if not problem_id:
        return settings.problem_dir
    for path in list_problem_dirs():
        data = load_yaml_or_json(path / "problem.yaml")
        if data.get("id") == problem_id:
            return path
    raise HTTPException(status_code=404, detail=f"problem not found: {problem_id}")


def problem_summary(problem_dir: Path) -> dict[str, object]:
    problem = load_problem_config(problem_dir)
    board = load_board_profile(settings.board_dir)
    return {
        "id": problem.id,
        "title": problem.name,
        "top_module": problem.top_module,
        "board_profile_id": board.id,
        "public_tests": count_jsonl(problem.public_tests_path),
        "hidden_tests": count_jsonl(problem.hidden_tests_path),
    }


def read_problem_files(root: Path, exclude_names: set[str] | None = None) -> list[dict[str, str]]:
    exclude_names = exclude_names or set()
    files: list[dict[str, str]] = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name not in exclude_names:
            files.append(
                {
                    "path": path.relative_to(root).as_posix(),
                    "content": path.read_text(encoding="utf-8"),
                }
            )
    return files


def read_problem_examples(problem_root: Path) -> list[dict[str, object]]:
    examples_root = problem_root / "examples"
    if not examples_root.exists():
        return []

    examples: list[dict[str, object]] = []
    for example_dir in sorted(path for path in examples_root.iterdir() if path.is_dir()):
        metadata_path = example_dir / "example.yaml"
        metadata: dict[str, Any] = load_yaml_or_json(metadata_path) if metadata_path.exists() else {}
        examples.append(
            {
                "id": str(metadata.get("id", example_dir.name)),
                "name": str(metadata.get("name", example_dir.name)),
                "expected_verdict": str(metadata.get("expected_verdict", "")),
                "recommended_mode": str(metadata.get("recommended_mode", "dry-run")),
                "description": str(metadata.get("description", "")),
                "files": read_problem_files(example_dir, {"example.yaml"}),
            }
        )
    return examples


def problem_bootstrap(problem_dir: Path) -> dict[str, object]:
    board = load_board_profile(settings.board_dir)
    problem = load_problem_config(problem_dir)
    return {
        "course": {"id": "computer-organization", "title": "Computer Organization and Digital Logic"},
        "lab": {"id": "lab-uart-smoke", "title": "Lab 0: FPGA UART Smoke Test"},
        "problem": {
            "id": problem.id,
            "title": problem.name,
            "top_module": problem.top_module,
            "allowed_extensions": sorted(problem.allowed_extensions),
        },
        "board": {
            "id": board.id,
            "name": board.name,
            "fpga_part": board.fpga_part,
            "device_count": len(board.devices),
        },
        "starter_files": read_problem_files(problem.starter_dir),
        "examples": read_problem_examples(problem.root),
        "default_mode": settings.worker_mode,
    }


def count_jsonl(path: Path) -> int:
    if not path.exists():
        return 0
    return len([line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()])


def load_tests_for_admin(problem: ProblemConfig) -> dict[str, object]:
    public_tests = load_uart_tests([problem.public_tests_path])
    hidden_tests = load_uart_tests([problem.hidden_tests_path])
    return {
        "problem_id": problem.id,
        "public_tests": [testcase_to_dict(test) for test in public_tests],
        "hidden_tests": [testcase_to_dict(test) for test in hidden_tests],
        "public_path": str(problem.public_tests_path),
        "hidden_path": str(problem.hidden_tests_path),
    }


def testcase_to_dict(test: UartTestcase) -> dict[str, object]:
    return {
        "name": test.name,
        "send": test.send,
        "expect": test.expect,
        "timeout_ms": test.timeout_ms,
        "retries": test.retries,
    }


def write_tests_for_admin(problem: ProblemConfig, public_tests: list[dict[str, object]], hidden_tests: list[dict[str, object]]) -> None:
    write_uart_tests_jsonl(problem.public_tests_path, [dict_to_testcase(test) for test in public_tests])
    write_uart_tests_jsonl(problem.hidden_tests_path, [dict_to_testcase(test) for test in hidden_tests])


def dict_to_testcase(raw: dict[str, object]) -> UartTestcase:
    try:
        return UartTestcase(
            name=str(raw["name"]),
            send=str(raw["send"]),
            expect=str(raw["expect"]),
            timeout_ms=int(raw.get("timeout_ms", 1000)),
            retries=int(raw.get("retries", 0)),
        )
    except KeyError as exc:
        raise HTTPException(status_code=400, detail=f"missing testcase field: {exc.args[0]}") from exc


def read_source_files(source_root: Path) -> list[dict[str, str]]:
    if not source_root.exists():
        return []
    files: list[dict[str, str]] = []
    for path in sorted(source_root.rglob("*")):
        if path.is_file():
            try:
                content = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                content = "<binary>"
            files.append({"path": path.relative_to(source_root).as_posix(), "content": content})
    return files


def read_uart_result(run_root: Path) -> dict[str, object] | None:
    result_path = run_root / "artifacts" / "uart_result.json"
    if not result_path.exists():
        return None
    return json.loads(result_path.read_text(encoding="utf-8"))
