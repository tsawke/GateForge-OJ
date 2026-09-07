from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from packages.shared.yaml_loader import load_yaml_or_json


@dataclass(frozen=True)
class BoardDevice:
    id: str
    profile: str
    hw_server_url: str
    jtag_filter: str
    uart_port: str
    baudrate: int
    power_relay_id: str | None = None


@dataclass(frozen=True)
class BoardProfile:
    id: str
    name: str
    root: Path
    fpga_part: str
    xdc_path: Path
    top_module_default: str
    vivado_executable: str
    devices: list[BoardDevice]


@dataclass(frozen=True)
class ProblemConfig:
    id: str
    name: str
    root: Path
    top_module: str
    public_tests_path: Path
    hidden_tests_path: Path
    starter_dir: Path
    allowed_extensions: set[str]
    max_file_bytes: int
    max_archive_bytes: int
    artifact_policy: dict[str, Any]


def load_board_profile(board_dir: str | Path) -> BoardProfile:
    root = Path(board_dir).resolve()
    data = load_yaml_or_json(root / "board.yaml")
    vivado = data.get("vivado", {})

    devices = [
        BoardDevice(
            id=item["id"],
            profile=item.get("profile", data["id"]),
            hw_server_url=item.get("hw_server_url", vivado.get("hw_server_url", "localhost:3121")),
            jtag_filter=item.get("jtag_filter", ""),
            uart_port=item.get("uart_port", ""),
            baudrate=int(item.get("baudrate", data.get("uart", {}).get("baudrate", 115200))),
            power_relay_id=item.get("power_relay_id"),
        )
        for item in data.get("devices", [])
    ]
    if not devices:
        raise ValueError(f"{root / 'board.yaml'} must define at least one board device")

    xdc_path = Path(data["xdc_path"])
    if not xdc_path.is_absolute():
        xdc_path = root / xdc_path

    return BoardProfile(
        id=data["id"],
        name=data.get("name", data["id"]),
        root=root,
        fpga_part=data["fpga_part"],
        xdc_path=xdc_path.resolve(),
        top_module_default=data.get("top_module_default", ""),
        vivado_executable=vivado.get("executable", "vivado"),
        devices=devices,
    )


def load_problem_config(problem_dir: str | Path) -> ProblemConfig:
    root = Path(problem_dir).resolve()
    data = load_yaml_or_json(root / "problem.yaml")
    limits = data.get("limits", {})
    tests = data.get("tests", {})
    files = data.get("files", {})

    public_tests = Path(tests.get("public", "public_tests.jsonl"))
    hidden_tests = Path(tests.get("hidden", "hidden_tests.jsonl"))
    starter_dir = Path(data.get("starter_dir", "starter"))

    return ProblemConfig(
        id=data["id"],
        name=data.get("name", data["id"]),
        root=root,
        top_module=data.get("top_module", ""),
        public_tests_path=(root / public_tests).resolve(),
        hidden_tests_path=(root / hidden_tests).resolve(),
        starter_dir=(root / starter_dir).resolve(),
        allowed_extensions=set(files.get("allowed_extensions", [".v", ".sv", ".vh", ".svh", ".mem", ".coe"])),
        max_file_bytes=int(limits.get("max_file_bytes", 2_000_000)),
        max_archive_bytes=int(limits.get("max_archive_bytes", 20_000_000)),
        artifact_policy=data.get("artifact_policy", {}),
    )
