# Stage 2.5 status: VERIFIED IN GITHUB WINDOWS CI

Verified on 2026-12-26 by GitHub Actions run #2:
- Commit: 9685c4e84954be2e19af416777d0425329abf059
- Runner: Windows Server 2025 (not Windows 11), Python 3.12.10
- Result: 17 passed, 0 failed, 0 skipped
- Dependency installation and `pip check`: passed
- Strict report command: passed
- Uvicorn startup/health endpoint: passed
- WebSocket authentication, disconnect and timeout tests: passed
- Simulator-to-dashboard integration and reconnect: passed
- 200-update responsiveness test: passed; longest measured UI-thread stall 7 ms
- Artifact: `ci-report` uploaded by the workflow

The report confirms that Qt ran offscreen. Visual layout, mouse/keyboard interaction, real Wi-Fi, firewall behaviour, a real Android phone, and Windows 11 have NOT been verified.

## Remaining limitations before Stage 3

- Server is loopback-only (127.0.0.1) and still uses a shared development token.
- No production pairing flow or TLS certificate trust/pinning.
- No Android app, usage history, notification sync, EXE or APK.
- No single-instance lock; dashboard lists are rebuilt on updates.
- Starlette emits a deprecation warning because the test client currently uses `httpx`; tests pass, but the test-client dependency should be reviewed.

## Decision

Stage 2.5 is complete for automated Windows CI. Stage 3 may begin: implement secure device pairing, per-device credentials, TLS for LAN transport, revocation, and explicit permission handling. Do not describe this CI result as a Windows 11 or real-device test.

See `SANDBOX_REPORT.md` for the earlier Linux run (13 passed, 4 skipped); it is superseded for CI verification by the Windows Actions report above.
