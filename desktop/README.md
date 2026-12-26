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
