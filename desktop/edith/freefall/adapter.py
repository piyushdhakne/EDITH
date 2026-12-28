"""Safe command construction and discovery for the official Freefall Windows CLI."""
from __future__ import annotations

import os
import shutil
from pathlib import Path


MODES = {"dry-run", "guide", "background"}


def find_client() -> str | None:
    """Find the official CLI, allowing an explicit path when PATH is not refreshed."""
    configured = os.environ.get("FREEFALL_WINDOWS_PATH", "").strip().strip('"')
    if configured:
        candidate = Path(configured).expanduser()
        return str(candidate) if candidate.is_file() else None
    return shutil.which("freefall-windows")


def build_command(task: str, mode: str = "dry-run",
                  private_app: str = "", executable: str = "freefall-windows"
                  ) -> tuple[str, list[str]]:
    task = task.strip()
    if not task:
        raise ValueError("Enter a task for Freefall.")
    if len(task) > 4000:
        raise ValueError("Freefall tasks must be 4,000 characters or fewer.")
    if "\\0" in task:
        raise ValueError("Freefall tasks cannot contain a null character.")
    if mode not in MODES:
        raise ValueError("Unsupported Freefall mode.")
    args = ["--text", task, "--mode", mode]
    if mode == "background":
        private_app = private_app.strip()
        if not private_app:
            raise ValueError("Background mode requires a target app executable name.")
        if len(private_app) > 120 or any(c in private_app for c in "\\r\\n\\0"):
            raise ValueError("Invalid target app executable name.")
        args.extend(["--private", private_app])
    elif private_app.strip():
        raise ValueError("A target app is only used in Background mode.")
    return str(Path(executable)), args
