from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path


def load_tests(path: Path) -> list[dict[str, object]]:
    tests: list[dict[str, object]] = []
    for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        test = json.loads(stripped)
        test.setdefault("name", f"case-{index}")
        test.setdefault("timeout_ms", 1000)
        test.setdefault("retries", 0)
        tests.append(test)
    return tests


def main() -> int:
    parser = argparse.ArgumentParser(description="GateForge UART JSONL batch tester")
    parser.add_argument("--port", required=True)
    parser.add_argument("--baudrate", required=True, type=int)
    parser.add_argument("--tests", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--transcript", required=True, type=Path)
    parser.add_argument("--reset-wait", default=1.0, type=float)
    args = parser.parse_args()

    try:
        import serial  # type: ignore
    except ModuleNotFoundError:
        print("pyserial is required for real UART mode", file=sys.stderr)
        return 4

    tests = load_tests(args.tests)
    cases: list[dict[str, object]] = []
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.transcript.parent.mkdir(parents=True, exist_ok=True)

    time.sleep(args.reset_wait)
    with serial.Serial(args.port, args.baudrate, timeout=0) as ser, args.transcript.open(
        "w", encoding="utf-8"
    ) as transcript:
        ser.reset_input_buffer()
        ser.reset_output_buffer()
        for test in tests:
            name = str(test["name"])
            send = str(test["send"])
            expect = str(test["expect"])
            timeout_ms = int(test.get("timeout_ms", 1000))
            retries = int(test.get("retries", 0))
            passed = False
            timed_out = False
            actual = ""

            for attempt in range(retries + 1):
                payload = (send + "\n").encode("utf-8")
                ser.write(payload)
                ser.flush()
                transcript.write(json.dumps({"case": name, "direction": "host", "data": send}) + "\n")

                deadline = time.time() + timeout_ms / 1000.0
                buffer = bytearray()
                while time.time() < deadline:
                    chunk = ser.read(1)
                    if not chunk:
                        time.sleep(0.005)
                        continue
                    if chunk in {b"\n", b"\r"} and buffer:
                        break
                    if chunk not in {b"\n", b"\r"}:
                        buffer.extend(chunk)

                if buffer:
                    actual = buffer.decode("utf-8", errors="replace")
                    transcript.write(
                        json.dumps({"case": name, "direction": "device", "data": actual}) + "\n"
                    )
                    passed = actual == expect
                    timed_out = False
                    if passed:
                        break
                else:
                    timed_out = True
                    print(f"timeout: {name} attempt {attempt + 1}", file=sys.stderr)

            cases.append(
                {
                    "name": name,
                    "passed": passed,
                    "timeout": timed_out,
                    "expected": expect,
                    "actual": actual or None,
                }
            )
            print(f"{name}: {'PASS' if passed else 'FAIL'}")

    result = {
        "ok": all(bool(case["passed"]) for case in cases),
        "timeout": any(bool(case["timeout"]) for case in cases),
        "cases": cases,
        "mode": "real",
    }
    args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    if result["ok"]:
        return 0
    if result["timeout"]:
        return 3
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
