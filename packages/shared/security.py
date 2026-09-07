from __future__ import annotations

import os
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path


class SecurityReject(Exception):
    """Raised when a submission violates the Stage 0 package policy."""


@dataclass(frozen=True)
class ExtractedFile:
    relative_path: str
    size: int
    path: Path


BLOCKED_EXTENSIONS = {".tcl", ".xdc", ".sh", ".bash", ".bat", ".cmd", ".ps1", ".exe", ".dll"}


def _is_inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def _safe_zip_name(name: str) -> str:
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or normalized.startswith("../"):
        raise SecurityReject(f"unsafe archive path: {name}")
    drive, _ = os.path.splitdrive(normalized)
    if drive:
        raise SecurityReject(f"absolute archive path is not allowed: {name}")
    parts = [part for part in normalized.split("/") if part]
    if any(part == ".." for part in parts):
        raise SecurityReject(f"path traversal is not allowed: {name}")
    if not parts:
        raise SecurityReject("empty archive member name")
    return "/".join(parts)


def validate_and_extract_zip(
    zip_path: str | Path,
    destination: str | Path,
    *,
    allowed_extensions: set[str],
    max_file_bytes: int,
    max_archive_bytes: int,
) -> list[ExtractedFile]:
    zip_file = Path(zip_path).resolve()
    destination_path = Path(destination).resolve()
    if not zip_file.exists():
        raise SecurityReject(f"submission archive does not exist: {zip_file}")
    if zip_file.stat().st_size > max_archive_bytes:
        raise SecurityReject("archive exceeds maximum compressed size")

    if destination_path.exists():
        shutil.rmtree(destination_path)
    destination_path.mkdir(parents=True, exist_ok=True)

    extracted: list[ExtractedFile] = []
    total_uncompressed = 0

    try:
        archive = zipfile.ZipFile(zip_file)
    except zipfile.BadZipFile as exc:
        raise SecurityReject("submission is not a valid zip archive") from exc

    with archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            safe_name = _safe_zip_name(info.filename)
            suffix = Path(safe_name).suffix.lower()
            if suffix in BLOCKED_EXTENSIONS:
                raise SecurityReject(f"blocked file extension in submission: {safe_name}")
            if suffix not in allowed_extensions:
                raise SecurityReject(f"file extension is not allowed: {safe_name}")
            if info.file_size > max_file_bytes:
                raise SecurityReject(f"file exceeds maximum size: {safe_name}")
            total_uncompressed += info.file_size
            if total_uncompressed > max_archive_bytes:
                raise SecurityReject("archive exceeds maximum uncompressed size")

            target = (destination_path / safe_name).resolve()
            if not _is_inside(target, destination_path):
                raise SecurityReject(f"unsafe extraction target: {safe_name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, target.open("wb") as sink:
                shutil.copyfileobj(source, sink)
            extracted.append(ExtractedFile(relative_path=safe_name, size=info.file_size, path=target))

    if not extracted:
        raise SecurityReject("submission archive is empty")
    return extracted


def collect_hdl_sources(source_root: str | Path) -> list[Path]:
    root = Path(source_root)
    sources = sorted(
        path.resolve()
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in {".v", ".sv"}
    )
    if not sources:
        raise SecurityReject("no Verilog/SystemVerilog source files were found")
    return sources


def contains_marker(source_root: str | Path, marker: str) -> bool:
    for path in Path(source_root).rglob("*"):
        if path.is_file() and path.suffix.lower() in {".v", ".sv", ".vh", ".svh", ".txt", ".md"}:
            try:
                if marker in path.read_text(encoding="utf-8", errors="ignore"):
                    return True
            except OSError:
                continue
    return False
