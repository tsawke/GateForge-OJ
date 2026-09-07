from __future__ import annotations

import json
import shutil
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from packages.shared.config import BoardDevice


class BoardUnavailable(Exception):
    pass


@dataclass(frozen=True)
class BoardLease:
    device: BoardDevice
    lease_id: str
    lock_dir: Path


class BoardLeaseManager:
    def __init__(self, lease_root: str | Path, *, ttl_seconds: int = 1800) -> None:
        self.lease_root = Path(lease_root)
        self.ttl_seconds = ttl_seconds
        self.lease_root.mkdir(parents=True, exist_ok=True)

    def acquire(
        self,
        device: BoardDevice,
        *,
        owner: str,
        wait_timeout_seconds: float = 30.0,
        poll_seconds: float = 0.25,
    ) -> BoardLease:
        deadline = time.time() + wait_timeout_seconds
        lock_dir = self.lease_root / f"{device.id}.lease"
        lease_id = str(uuid.uuid4())

        while True:
            now = time.time()
            self._remove_if_expired(lock_dir, now)
            try:
                lock_dir.mkdir()
                metadata = {
                    "lease_id": lease_id,
                    "device_id": device.id,
                    "owner": owner,
                    "created_at": now,
                    "expires_at": now + self.ttl_seconds,
                }
                (lock_dir / "lease.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
                return BoardLease(device=device, lease_id=lease_id, lock_dir=lock_dir)
            except FileExistsError:
                if now >= deadline:
                    raise BoardUnavailable(f"board is already leased: {device.id}")
                time.sleep(poll_seconds)

    def acquire_any(
        self,
        devices: list[BoardDevice],
        *,
        owner: str,
        wait_timeout_seconds: float = 30.0,
        poll_seconds: float = 0.25,
    ) -> BoardLease:
        if not devices:
            raise BoardUnavailable("no board devices are configured")

        deadline = time.time() + wait_timeout_seconds
        last_error: BoardUnavailable | None = None
        while True:
            remaining = max(0.0, deadline - time.time())
            for device in devices:
                try:
                    return self.acquire(
                        device,
                        owner=owner,
                        wait_timeout_seconds=0.0,
                        poll_seconds=poll_seconds,
                    )
                except BoardUnavailable as exc:
                    last_error = exc
            if time.time() >= deadline:
                raise BoardUnavailable(
                    f"all configured boards are leased or unavailable: {', '.join(device.id for device in devices)}"
                ) from last_error
            time.sleep(min(poll_seconds, remaining))

    def release(self, lease: BoardLease) -> None:
        lease_file = lease.lock_dir / "lease.json"
        try:
            data = json.loads(lease_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        if data.get("lease_id") == lease.lease_id:
            shutil.rmtree(lease.lock_dir, ignore_errors=True)

    @staticmethod
    def _remove_if_expired(lock_dir: Path, now: float) -> None:
        lease_file = lock_dir / "lease.json"
        if not lease_file.exists():
            return
        try:
            data = json.loads(lease_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if float(data.get("expires_at", 0)) <= now:
            shutil.rmtree(lock_dir, ignore_errors=True)
