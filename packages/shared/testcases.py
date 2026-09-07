from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class UartTestcase:
    name: str
    send: str
    expect: str
    timeout_ms: int = 1000
    retries: int = 0


def load_uart_tests(paths: list[str | Path]) -> list[UartTestcase]:
    tests: list[UartTestcase] = []
    for path_like in paths:
        path = Path(path_like)
        if not path.exists():
            continue
        for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            raw: dict[str, Any] = json.loads(stripped)
            tests.append(
                UartTestcase(
                    name=raw.get("name", f"{path.stem}:{index}"),
                    send=str(raw["send"]),
                    expect=str(raw["expect"]),
                    timeout_ms=int(raw.get("timeout_ms", 1000)),
                    retries=int(raw.get("retries", 0)),
                )
            )
    return tests


def write_uart_tests_jsonl(path: str | Path, tests: list[UartTestcase]) -> None:
    output = Path(path)
    with output.open("w", encoding="utf-8") as handle:
        for test in tests:
            handle.write(
                json.dumps(
                    {
                        "name": test.name,
                        "send": test.send,
                        "expect": test.expect,
                        "timeout_ms": test.timeout_ms,
                        "retries": test.retries,
                    },
                    ensure_ascii=True,
                )
                + "\n"
            )
