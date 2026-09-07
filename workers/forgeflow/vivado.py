from __future__ import annotations

import subprocess
import time
from pathlib import Path

from packages.shared.config import BoardProfile, ProblemConfig
from packages.shared.events import PipelineLogger
from packages.shared.security import contains_marker


class VivadoBuildError(Exception):
    pass


def write_sources_file(path: str | Path, sources: list[Path]) -> Path:
    output = Path(path)
    with output.open("w", encoding="utf-8") as handle:
        for source in sources:
            handle.write(str(source.resolve()).replace("\\", "/") + "\n")
    return output


def run_vivado_build(
    *,
    mode: str,
    board: BoardProfile,
    problem: ProblemConfig,
    sources: list[Path],
    source_root: str | Path,
    run_root: str | Path,
    logger: PipelineLogger,
    timeout_seconds: int = 900,
) -> tuple[Path, Path]:
    run_path = Path(run_root)
    artifact_dir = run_path / "artifacts"
    build_dir = run_path / "vivado_work"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    build_dir.mkdir(parents=True, exist_ok=True)
    sources_file = write_sources_file(build_dir / "sources.f", sources)
    bitstream_path = artifact_dir / f"{problem.id}.bit"
    vivado_log_path = artifact_dir / "vivado.log"

    if mode == "dry-run":
        logger.status("SYNTHESIS")
        time.sleep(0.05)
        logger.log("SYNTHESIS", f"DRY-RUN: read {len(sources)} HDL source file(s)")
        logger.log("SYNTHESIS", f"DRY-RUN: top module {problem.top_module}")
        if contains_marker(source_root, "GATEFORGE_BUILD_ERROR"):
            vivado_log_path.write_text("ERROR: [Synth 8-439] simulated syntax error\n", encoding="utf-8")
            logger.log("SYNTHESIS", "ERROR: [Synth 8-439] simulated syntax error", level="error")
            raise VivadoBuildError("simulated synthesis/build error")

        logger.status("IMPLEMENTATION")
        time.sleep(0.05)
        logger.log("IMPLEMENTATION", f"DRY-RUN: targeting FPGA part {board.fpga_part}")
        logger.log("IMPLEMENTATION", f"DRY-RUN: using server XDC {board.xdc_path}")

        logger.status("BITSTREAM")
        time.sleep(0.05)
        if contains_marker(source_root, "GATEFORGE_BITSTREAM_FAIL"):
            vivado_log_path.write_text("ERROR: [Drc 23-20] simulated bitstream DRC failure\n", encoding="utf-8")
            logger.log("BITSTREAM", "ERROR: [Drc 23-20] simulated bitstream DRC failure", level="error")
            raise VivadoBuildError("simulated bitstream generation failure")
        bitstream_path.write_bytes(b"GATEFORGE_DRY_RUN_BITSTREAM\n")
        vivado_log_path.write_text(
            "\n".join(
                [
                    "Vivado dry-run transcript",
                    f"sources_file={sources_file}",
                    f"xdc={board.xdc_path}",
                    f"top={problem.top_module}",
                    f"part={board.fpga_part}",
                    "write_bitstream completed",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        logger.log("BITSTREAM", f"DRY-RUN: generated mock bitstream {bitstream_path}")
        return bitstream_path, vivado_log_path

    logger.status("SYNTHESIS", "Starting Vivado batch build")
    script = Path("scripts/vivado/build.tcl").resolve()
    command = [
        board.vivado_executable,
        "-mode",
        "batch",
        "-source",
        str(script),
        "-tclargs",
        str(build_dir.resolve()),
        str(sources_file.resolve()),
        str(board.xdc_path.resolve()),
        problem.top_module,
        board.fpga_part,
        str(bitstream_path.resolve()),
    ]
    logger.log("SYNTHESIS", "Vivado command prepared from server-controlled Tcl template")

    with vivado_log_path.open("w", encoding="utf-8", errors="replace") as log:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(build_dir),
        )
        assert process.stdout is not None
        try:
            for line in process.stdout:
                log.write(line)
                upper = line.upper()
                level = "error" if "ERROR:" in upper or "CRITICAL WARNING:" in upper else "info"
                logger.log("SYNTHESIS", line.rstrip(), level=level)
            exit_code = process.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired as exc:
            process.kill()
            raise VivadoBuildError("Vivado build timed out") from exc

    logger.status("IMPLEMENTATION", "Vivado implementation completed inside batch flow")
    logger.status("BITSTREAM", "Checking generated bitstream")
    if exit_code != 0:
        raise VivadoBuildError(f"Vivado build failed with exit code {exit_code}")
    if not bitstream_path.exists():
        raise VivadoBuildError("Vivado completed but did not produce the expected bitstream")
    logger.log("BITSTREAM", f"Generated bitstream {bitstream_path}")
    return bitstream_path, vivado_log_path
