# EDITH Desktop

EDITH Desktop is the primary Windows application and the local PC endpoint for EDITH Mobile. Freefall is integrated into the desktop app as its screen-aware task engine. The Android app is a telemetry client only.

## Secure phone pairing

1. Start EDITH Desktop on the Windows PC.
2. Open **Connection → Generate pairing QR**.
3. Keep the PC and phone on the same trusted private Wi-Fi network.
4. Open EDITH Mobile on Android and scan the QR.
5. The Android app verifies the QR's SHA-256 certificate fingerprint before redeeming the one-time code.
6. After pairing, the phone sends device status to EDITH Desktop over WSS.

Security properties:
- Pairing codes are single-use, expire after 120 seconds and are limited to five attempts.
- Only SHA-256 token digests are stored in %LOCALAPPDATA%\EDITH\pairing.json.
- Android stores its per-device token in encrypted shared preferences.
- The desktop requires the per-device bearer credential over WSS.
- Devices can be revoked from the Connection screen.
- The self-signed TLS certificate and private key are stored under %LOCALAPPDATA%\EDITH\tls\; the fingerprint is displayed in the Connection screen and included in the QR for pinning.
- Pair only on a trusted private network. Do not port-forward the EDITH port to the public internet.
- If Windows Firewall asks, allow EDITH only on trusted private networks.

The Android client sends phone telemetry only: model, Android version, battery level and temperature, charging state, network transport, free storage and screen-interactive state. It does not host Freefall, assistant chat or PC controls.

Telemetry is sent about every 15 seconds while EDITH Mobile is open. The app automatically retries temporary connection failures, but this build does not run a background service; Android may pause telemetry when the app is backgrounded or closed.

The desktop's device-status and app-activity consent toggles control which fields EDITH accepts. The current Android client sends device status and screen-interactive state; it does not read the foreground app name, notifications or location.

## Freefall integration

The **Freefall** page in EDITH Desktop discovers and launches the official freefall-windows client. Install the official Windows MSI from:

https://github.com/walidboulanouar/freefall/releases/latest

After installing, open a new terminal or restart EDITH so the MSI's PATH change is visible. If EDITH cannot find the client, set the `FREEFALL_WINDOWS_PATH` environment variable to the full path of `freefall-windows.exe` and restart EDITH.

Available modes:
- **Dry run** (default): plan without injecting input.
- **Guide**: explain and point without acting.
- **Background**: act only inside the explicitly named target app. EDITH asks for confirmation before launch; Freefall's own safety checks remain active.

Freefall owns its model/provider configuration. For local Ollama use, configure Freefall's user config at %USERPROFILE%\.config\freefall\config.toml:

```toml
provider = "ollama:YOUR_INSTALLED_MODEL"
decider = "local"

[base_urls]
ollama = "http://localhost:11434/v1"
```

Replace the placeholder with a model already installed in Ollama. Start Ollama before running Freefall. A standard local Ollama server does not require an API key. EDITH never copies provider credentials into its own database or Android app.

Freefall may capture screen content and send it to the configured model provider. Review Freefall's own privacy and provider settings before use. Use a local model if screen content must stay on the PC.

EDITH keeps a local Freefall task history containing the submitted task text, execution mode, timestamps and final status/exit code. It does not save screen captures or Freefall's streamed output in this history. Use **Privacy → Delete all history** to clear it.

## Development

From PowerShell inside EDITH\desktop (Python 3.12):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m unittest discover -s tests -t . -v
.\.venv\Scripts\python run.py
```

The legacy fake-phone simulator is a loopback-only development tool and uses the development token. It is not the secure Android pairing client.

## Current CI package formats

The latest CI artifacts are development builds: `EDITH-Mobile-debug` is an Android debug APK, and `EDITH-windows-dev` is a PyInstaller onedir bundle containing `EDITH.exe` plus its support files. The Windows artifact is not yet a one-click setup installer.

## Validation boundary

Automated CI validates the desktop code and Android debug APK build. It does not prove the app has been tested on the target Windows 11 PC or a physical Android phone. Complete those end-to-end checks before treating the current build as a finished release.
