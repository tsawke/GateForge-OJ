from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_yaml_or_json(path: str | Path) -> dict[str, Any]:
    """Load YAML when PyYAML is present; otherwise accept JSON-compatible YAML."""

    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8")

    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(text)
    except ModuleNotFoundError:
        loaded = json.loads(text)

    if not isinstance(loaded, dict):
        raise ValueError(f"{file_path} must contain a mapping")
    return loaded
