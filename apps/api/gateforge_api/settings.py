from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[3]


def _path_from_env(name: str, default: str) -> Path:
    value = os.getenv(name, default)
    path = Path(value)
    if not path.is_absolute():
        path = ROOT_DIR / path
    return path.resolve()


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv(
        "GATEFORGE_DATABASE_URL",
        f"sqlite:///{(ROOT_DIR / 'storage/api/gateforge.db').as_posix()}",
    )
    redis_url: str = os.getenv("GATEFORGE_REDIS_URL", "redis://localhost:6379/0")
    queue_mode: str = os.getenv("GATEFORGE_QUEUE_MODE", "inline")
    worker_mode: str = os.getenv("GATEFORGE_WORKER_MODE", "dry-run")
    storage_root: Path = _path_from_env("GATEFORGE_STORAGE_ROOT", "storage/api")
    problem_dir: Path = _path_from_env("GATEFORGE_PROBLEM_DIR", "problems/uart-echo-smoke")
    board_dir: Path = _path_from_env("GATEFORGE_BOARD_DIR", "boards/ego1-artix7")
    cors_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv(
            "GATEFORGE_CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if origin.strip()
    )


settings = Settings()
