"""Command adapter for the official Freefall CLI and Windows preview."""
from __future__ import annotations
import os
import shutil
from pathlib import Path

MAX_PROMPT_LENGTH = 4000
WINDOWS_MODES = {"dry-run", "guide", "background"}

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
    return ["--help"] if is_windows_preview_client(executable) else ["doctor"]

def build_task_args(prompt: str, provider: str | None = None, executable: str | None = None,
                    mode: str = "dry-run", private_app: str | None = None,
                    allow_background: bool = False) -> list[str]:
    """Build a constrained request. Never add Freefall live mode."""
    prompt = prompt.strip()
    if not prompt:
        raise ValueError("Enter a request first.")
    if len(prompt) > MAX_PROMPT_LENGTH:
        raise ValueError(f"Requests must be {MAX_PROMPT_LENGTH} characters or fewer.")
    if is_windows_preview_client(executable):
        if mode not in WINDOWS_MODES:
            raise ValueError("Choose Dry-run, Guide or Background mode.")
        args = ["--text", prompt]
        if mode != "dry-run":
            args.extend(["--mode", mode])
        if mode == "background":
            app = (private_app or "").strip()
            if not app:
                raise ValueError("Enter the target application executable for Background mode.")
            if any(ch.isspace() for ch in app):
                raise ValueError("Use the application executable name only, without a path or spaces.")
            if not allow_background:
                raise ValueError("Confirm that Freefall may act only inside the selected application.")
            args.extend(["--private", app])
        elif private_app and private_app.strip():
            raise ValueError("A target application is only used with Background mode.")
        if provider and provider.strip():
            raise ValueError("Choose the model in the Freefall Windows app. The Windows task client uses the brain configured there.")
        return args
    if mode != "dry-run":
        raise ValueError("This Freefall CLI supports Dry-run here. Use the Windows preview client for Guide or Background mode.")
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
