# EDITH + Freefall integration

EDITH Desktop is the primary application and command centre. Freefall is the
desktop computer-use engine EDITH launches for screen-aware tasks. The Android
app is a telemetry client only: it sends phone status to EDITH and does not host
the assistant or duplicate desktop features.

## Windows integration

EDITH integrates the official Freefall Windows preview through its supported
`freefall-windows` command-line client. It does not fork, copy, or silently
replace Freefall. Install Freefall from the official release page:

https://github.com/walidboulanouar/freefall/releases/latest

After installation, open a new terminal or restart EDITH so the MSI's PATH
change is visible. EDITH checks for `freefall-windows` and launches it with an
argument list (never through a shell).

## Modes and safety

- **Dry run** is the default. Freefall plans the task and shows what it would
  do; it does not click or type.
- **Guide** explains and points without acting.
- **Background** is available only when an explicit target application
  executable is supplied. Freefall scopes work to that app. EDITH asks for
  confirmation before starting this mode; Freefall's own safety checks and
  confirmations remain in force.
- EDITH never auto-approves Freefall prompts and never enables a hidden
  unattended execution mode. Freefall's own Escape-twice stop remains
  available.

Freefall may capture screen content and send it to the configured model
provider. The user must review Freefall's own consent and provider settings.
Use a local model if screen content must stay on the PC.

## Model configuration

Freefall owns its model/provider configuration. EDITH does not copy API keys
into its database, logs, Android app, or phone telemetry channel. Configure
Freefall itself to use a supported local Ollama model or another provider.
The Windows preview is still experimental and must be validated on the user's
Windows 11 machine before relying on computer-control actions.

## Current scope

The EDITH Freefall page can discover the installed Windows client, launch
text tasks in Dry run, Guide, or explicitly scoped Background mode, show
stdout/stderr, and stop a running task. This is the first integration slice,
not the final assistant experience. Shared EDITH conversation memory, voice
orchestration, and approval-aware action routing are subsequent integration
work.

## Android scope

The Android app is not an assistant. Its job is to pair with EDITH Desktop and
send phone telemetry such as battery, charging, network and storage status.
App usage or notification data must be added only as separate, opt-in telemetry
capabilities with clear Android permissions.
