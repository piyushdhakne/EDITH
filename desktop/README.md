# EDITH Desktop (Stage 2, development build)

Loopback only (127.0.0.1) with a development token. Not for Wi-Fi use until Stage 3.

## Setup (PowerShell, inside EDITH\desktop, Python 3.12)
    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.txt
    .\.venv\Scripts\python -m unittest discover -s tests -t . -v

## Run
Window 1 (desktop; starts the backend itself):
    .\.venv\Scripts\python run.py
In the app, Privacy page: tick "Device status" and "App activity".

Window 2 (simulated phone):
    .\.venv\Scripts\python -m tools.fake_phone
Type `b 55`, `a Chrome`, then `q` to go offline.

Backend alone, without GUI (instead of run.py):
    .\.venv\Scripts\python run_backend.py

## Live PC telemetry

The dashboard samples CPU, RAM, disk capacity and (when the NVIDIA driver exposes
`nvidia-smi`) GPU name/utilisation from the local Windows PC. Unsupported GPU
telemetry is shown as unavailable rather than replaced with demo values.

## Build a portable Windows executable

On Windows with Python 3.12 installed, open PowerShell in this folder and run:

    .\build_windows.ps1

The script installs the pinned-range dependencies, runs the strict test suite,
and creates `dist\EDITH\EDITH.exe` plus its required runtime files. Keep the
whole `dist\EDITH` folder together. This is a portable build, not yet a signed
installer. A Windows build artifact is also produced by the
`Windows desktop build` workflow.

The app stores its database and log under `%LOCALAPPDATA%\EDITH`. GitHub is
only used to develop and distribute builds; the installed app does not need it.

## Freefall assistant integration

The Overview dashboard embeds the Freefall chat panel. EDITH detects the official
`freefall-windows` preview client first, then the Python `freefall` CLI. For the
Windows MSI client, EDITH submits `freefall-windows --text "<request>"`; Freefall
defaults to Dry-run unless its explicit `--live` flag is supplied. The Python CLI
uses `freefall run --dry-run --text "<request>"` and can accept a
`vendor:model` provider.

The Freefall Windows brain must be installed and configured with Freefall's own
first-run setup. EDITH does not fabricate a connected state or silently configure
a model. The user must review and explicitly approve Freefall's provider/data
sharing prompt when it appears. EDITH never adds `--live` or auto-accepts consent.
The Windows client is preview software and requires real-device testing.

Freefall's official project and Windows support notes:
https://github.com/walidboulanouar/freefall
