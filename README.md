# EDITH

**EDITH is a personal Windows command centre.** The Windows desktop app is the primary product. Freefall is the integrated screen-aware AI/computer-use engine inside EDITH. The Android app is deliberately a small companion that sends phone telemetry to the PC; it is not a second assistant.

## Project components

| Component | Responsibility |
|---|---|
| EDITH Desktop | Main Windows interface, local data, device dashboard, Freefall workspace |
| Freefall | Screen-aware task planning and computer use on the Windows PC, with its own model configuration and safety checks |
| EDITH Mobile | Securely pairs to the PC and sends phone status (battery, charging, temperature, network, storage and screen state) |
| EDITH Core | Local database, TLS/WSS endpoint, one-time pairing, per-device credentials and permission-aware telemetry |
| EDITH Web Preview | Public, sample-data-only visual preview; not connected to devices or PC controls |

## Current status

- Desktop foundation, local database, TLS pairing endpoint and device revocation are implemented.
- Android QR pairing and telemetry client are implemented; the APK is a development build and still needs physical-device validation.
- EDITH has a dedicated Freefall page that discovers and launches the official Windows client in Dry run, Guide or explicitly scoped Background mode.
- The web preview is published with GitHub Pages.
- Remaining product work includes testing on the actual Windows 11 PC and Android phone, deeper EDITH-to-Freefall task/context integration, voice workflow, approval-aware actions, and final packaging/signing.

Do not treat a green CI build as proof of physical-device functionality. The Windows desktop and Android APK still need end-to-end testing on the target devices.

## Web preview

[Open EDITH Web Preview](https://piyushdhakne.github.io/EDITH/)

The preview uses illustrative data only. It cannot see or control your PC or phone.

## Run EDITH Desktop (development)

Requirements: Windows 11, Python 3.12.

From PowerShell:

```powershell
cd desktop
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python run.py
```

Run tests:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -t . -v
```

See [desktop setup and pairing](desktop/README.md).

## Freefall setup

Install the official Freefall Windows MSI from the [Freefall releases page](https://github.com/walidboulanouar/freefall/releases/latest), then open a new terminal so its PATH entry is available. EDITH's Freefall page checks for `freefall-windows`.

Freefall owns its model/provider configuration. To use a local Ollama model, configure Freefall's user config (normally `%USERPROFILE%\.config\freefall\config.toml`) with your installed model name:

```toml
provider = "ollama:YOUR_INSTALLED_MODEL"
decider = "local"

[base_urls]
ollama = "http://localhost:11434/v1"
```

Replace `YOUR_INSTALLED_MODEL` with a model already available in your local Ollama installation. Start Ollama before using Freefall. No API key is needed for a standard local Ollama server. Keep Freefall's own confirmation and safety settings enabled. EDITH does not copy model credentials into its database or Android app.

Freefall task modes exposed in EDITH:
- **Dry run**: plans without injecting input (default).
- **Guide**: explains and points without acting.
- **Background**: limited to the explicitly named target application and requires confirmation in EDITH; Freefall's own safety checks remain active.

## Android telemetry

See [EDITH Mobile](app/README.md). The phone connects only to the paired PC over the local trusted network. It is not an assistant/chat client.

## Branch and release policy

Development work is kept on feature branches and reviewed through pull requests. Do not merge until automated checks pass and real Windows/Android testing is complete. GitHub is source control and CI; normal EDITH use must not depend on GitHub.
