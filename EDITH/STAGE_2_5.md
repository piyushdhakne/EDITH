# Stage 2.5 status: prepared, NOT yet verified on Windows

- SANDBOX_REPORT.md: real results from Claude's Linux sandbox. Integration tests skipped there.
- Run: push this folder's contents (including .github) to the root of a GitHub repository,
  open Actions. Steps: docs/CI_SETUP.md.

## Limitations
- CI uses Windows Server, not Windows 11. Qt runs offscreen: no visual or input verification.
- The simulator runs on the same machine (127.0.0.1): no Wi-Fi, firewall or real phone.
- No TLS or pairing; shared development token; development database.
- No single-instance lock. Lists are rebuilt on every update.
- No Android app, usage history, notifications, .exe or .apk.
