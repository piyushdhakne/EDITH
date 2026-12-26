# Freefall integration (proposal only, not implemented, Freefall not run)

Official source: https://github.com/walidboulanouar/freefall (MIT, v0.3.1 inspected).
Windows is a preview: CLI client, dry-run by default, background mode for one named app,
no Drive mode, confirmations denied without a UI, voice not shown as working.

    EDITH UI > AI Engine Manager > Freefall adapter > freefall-windows > Freefall brain > model (e.g. Ollama)
    EDITH phone backend (8765) and database stay separate from all of this.

- Install: official MSI, SHA-256 checked. Not copied or forked.
- Launch: one `freefall-windows` process per task; it starts its bundled brain.
  Use `--brain ws://127.0.0.1:8865/v1/session` to avoid EDITH's port 8765.
- Communicate: task text in, output and exit code back. MCP later.
- Shutdown: end the client EDITH started; its brain exits with it. Test this.
- Safety: dry-run default, never auto-approve, ask before any screen frame is shared,
  no notifications or database access fed to the engine.
- Replace engines: interface detect, capabilities, health, run_task, stop, shutdown.
  Existing adapter: settings change. New engine type: new adapter (plugin or rebuild).
- Cost labels: Demo / Local / Paid cloud / Subscription. Local needs a vision model.
- First step: manual trial on a real Windows PC before writing integration code.
