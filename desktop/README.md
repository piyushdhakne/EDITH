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
