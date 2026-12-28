"""Read-only live telemetry for the local Windows desktop.

The monitor never fabricates values: unsupported metrics are returned as None.
"""
from __future__ import annotations

import shutil
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

import psutil


@dataclass(frozen=True)
class SystemSnapshot:
    cpu_percent: Optional[float]
    memory_percent: Optional[float]
    memory_used_gb: Optional[float]
    memory_total_gb: Optional[float]
    disk_percent: Optional[float]
    disk_free_gb: Optional[float]
    gpu_name: Optional[str]
    gpu_percent: Optional[float]
    uptime_seconds: float
    sampled_at: float

    def as_dict(self) -> dict:
        return asdict(self)


class SystemMonitor:
    """Collect lightweight host metrics; safe to poll from a UI timer."""

    def __init__(self, root: str | Path | None = None):
        self.root = Path(root) if root else Path.home().anchor or "/"
        self._last_cpu = None

    @staticmethod
    def _gb(value: int) -> float:
        return round(value / (1024 ** 3), 1)

    def _gpu(self) -> tuple[Optional[str], Optional[float]]:
        executable = shutil.which("nvidia-smi")
        if not executable:
            return None, None
        try:
            result = subprocess.run(
                [executable, "--query-gpu=name,utilization.gpu",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=1.5, check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if result.returncode != 0 or not result.stdout.strip():
                return None, None
            name, separator, usage = result.stdout.strip().splitlines()[0].partition(",")
            if not separator:
                return name.strip() or None, None
            try:
                percent = float(usage.strip())
            except ValueError:
                percent = None
            return name.strip() or None, percent
        except (OSError, subprocess.SubprocessError, ValueError):
            return None, None

    def sample(self) -> SystemSnapshot:
        cpu = psutil.cpu_percent(interval=None)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage(str(self.root))
        gpu_name, gpu_percent = self._gpu()
        return SystemSnapshot(
            cpu_percent=round(cpu, 1),
            memory_percent=round(memory.percent, 1),
            memory_used_gb=self._gb(memory.used),
            memory_total_gb=self._gb(memory.total),
            disk_percent=round(disk.percent, 1),
            disk_free_gb=self._gb(disk.free),
            gpu_name=gpu_name,
            gpu_percent=round(gpu_percent, 1) if gpu_percent is not None else None,
            uptime_seconds=max(0.0, time.time() - psutil.boot_time()),
            sampled_at=time.time(),
        )
