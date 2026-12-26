"""Safe command adapter for the official Freefall CLI.

EDITH starts Freefall in explicit dry-run mode. It never silently enables live
mouse/keyboard actions or auto-accepts Freefall's data-sharing consent prompt.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path


MAX_PROMPT_LENGTH = 4000


def find_freefall_executable() -> str | None:
    """Find the official Freefall CLI without guessing install locations."""
    for candidate in ("freefall", "freefall.exe"):
        found = shutil.which(candidate)
        if found:
            return str(Path(found))
    return None


def build_doctor_args() -> list[str]:
    return ["doctor"]


def build_task_args(prompt: str, provider: str | None = None) -> list[str]:
    """Build a non-executing dry-run request; live mode is intentionally absent."""
    prompt = prompt.strip()
    if not prompt:
        raise ValueError("Enter a request first.")
    if len(prompt) > MAX_PROMPT_LENGTH:
        raise ValueError(f"Requests must be {MAX_PROMPT_LENGTH} characters or fewer.")
    args = ["run", "--dry-run", "--text", prompt]
    if provider:
        provider = provider.strip()
        if not provider or any(ch.isspace() for ch in provider):
            raise ValueError("Provider must be a single provider:model value.")
        args.extend(["--provider", provider])
    return args


def freefall_environment() -> dict[str, str]:
    """Return a minimal inherited environment for the child process."""
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    return env
