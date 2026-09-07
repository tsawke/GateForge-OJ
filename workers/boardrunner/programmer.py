from __future__ import annotations

import subprocess
from pathlib import Path

from packages.shared.config import BoardDevice, BoardProfile
from packages.shared.events import PipelineLogger


class ProgrammingError(Exception):
    pass


def program_bitstream(
    *,
    mode: str,
    board: BoardProfile,
    device: BoardDevice,
    bitstream_path: str | Path,
    run_root: str | Path,
    logger: PipelineLogger,
    timeout_seconds: int = 180,
) -> Path:
    run_path = Path(run_root)
    log_path = run_path / "artifacts" / "programming.log"
    status_path = run_path / "artifacts" / "programming_status.json"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    if mode == "dry-run":
        text = (
            f"DRY-RUN: would connect to {device.hw_server_url}, select '{device.jtag_filter}', "
            f"and program {bitstream_path}"
        )
        log_path.write_text(text + "\nDONE=1\n", encoding="utf-8")
        status_path.write_text('{"programmed": true, "done": true, "mode": "dry-run"}\n', encoding="utf-8")
        logger.log("PROGRAMMING", text)
        logger.log("PROGRAMMING", "DRY-RUN: DONE status accepted")
        return log_path

    script = Path("scripts/vivado/program.tcl").resolve()
    command = [
        board.vivado_executable,
        "-mode",
        "batch",
        "-source",
        str(script),
        "-tclargs",
        device.hw_server_url,
        device.jtag_filter,
        str(Path(bitstream_path).resolve()),
        str(status_path.resolve()),
    ]

    logger.log("PROGRAMMING", "Starting Vivado hardware programming batch")
    with log_path.open("w", encoding="utf-8", errors="replace") as log:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert process.stdout is not None
        try:
            for line in process.stdout:
                log.write(line)
                logger.log("PROGRAMMING", line.rstrip())
            exit_code = process.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired as exc:
            process.kill()
            raise ProgrammingError("Vivado programming timed out") from exc

    if exit_code != 0:
        raise ProgrammingError(f"Vivado programming failed with exit code {exit_code}")
    logger.log("PROGRAMMING", "Vivado programming completed")
    return log_path


def reset_board(*, mode: str, device: BoardDevice, logger: PipelineLogger) -> None:
    if mode == "dry-run":
        logger.log("PROGRAMMING", "DRY-RUN: board reset wait completed")
        return
    if device.power_relay_id:
        logger.log("PROGRAMMING", f"Power relay reset requested: {device.power_relay_id}")
    else:
        logger.log("PROGRAMMING", "No power relay configured; relying on programmed design reset path")
