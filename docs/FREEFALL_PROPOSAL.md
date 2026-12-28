# Freefall integration status

This file is retained as the original design note. The integration is no longer
proposal-only; see [FREEFALL_INTEGRATION.md](FREEFALL_INTEGRATION.md).

## Confirmed upstream capabilities

Official source: https://github.com/walidboulanouar/freefall

Freefall is a model-agnostic screen and voice computer-use agent. Its Windows
client is an experimental preview. The supported Windows command is
`freefall-windows`, which starts or connects to its local brain and accepts
task text. Supported modes include dry-run, guide and background. Background
mode requires a named target application. Dry-run is the default and does not
post mouse or keyboard input.

## EDITH integration direction

- EDITH Desktop is the main application and command centre.
- Freefall is integrated as EDITH's screen-aware task execution engine.
- EDITH launches the official Freefall Windows client without a shell.
- EDITH defaults to dry-run; Guide is non-acting; Background requires an
  explicitly named application and a confirmation in EDITH.
- Freefall's own consent, safety gate and stop controls remain active.
- Freefall retains ownership of model/provider configuration. EDITH must not
  copy provider keys into its database or Android app.
- Android is a phone telemetry client only, not a second assistant.

## Remaining integration work

The first desktop UI/adapter slice is implemented. Still required: test with
the official Windows MSI on Windows 11, validate the configured local Ollama
model, improve task/result history, add voice orchestration, and connect
EDITH's memory and approval model to Freefall without bypassing Freefall's
safety gate. Do not describe these later steps as complete until verified.
