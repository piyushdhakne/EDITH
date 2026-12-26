"""Command adapter for the official Freefall CLI and Windows preview."""
from __future__ import annotations
import os
import shutil
from pathlib import Path

MAX_PROMPT_LENGTH = 4000

def find_freefall_executable() -> str | None:
    """Prefer the native Windows preview client, then the Python CLI."""
    for candidate in ("freefall-windows", "freefall-windows.exe", "freefall", "freefall.exe"):
        found = shutil.which(candidate)
        if found:
            return str(Path(found))
    return None

def is_windows_preview_client(executable: str | None) -> bool:
    return bool(executable and Path(executable).stem.casefold() == "freefall-windows")

def build_doctor_args(executable: str | None = None) -> list[str]:
    if is_windows_preview_client(executable):
        return ["--help"]
    return ["doctor"]

def build_task_args(prompt: str, provider: str | None = None, executable: str | None = None) -> list[str]:
    """Build a dry-run request; never add Freefall live mode."""
    prompt = prompt.strip()
    if not prompt:
        raise ValueError("Enter a request first.")
    if len(prompt) > MAX_PROMPT_LENGTH:
        raise ValueError(f"Requests must be {MAX_PROMPT_LENGTH} characters or fewer.")
    if is_windows_preview_client(executable):
        if provider and provider.strip():
            raise ValueError("Choose the model in the Freefall Windows app. The Windows task client uses the brain configured there.")
        return ["--text", prompt]
    args = ["run", "--dry-run", "--text", prompt]
    if provider:
        provider = provider.strip()
        if not provider or any(ch.isspace() for ch in provider):
            raise ValueError("Provider must be a single provider:model value.")
        args.extend(["--provider", provider])
    return args

def freefall_environment() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    return env
