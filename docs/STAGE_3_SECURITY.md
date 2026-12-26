# Stage 3 — secure phone pairing

Status: implementation started on branch `stage3-secure-pairing`. LAN access remains disabled.

## Security requirements

1. A desktop-generated pairing code is single-use, expires after five minutes, and is rate-limited.
2. Each phone receives its own high-entropy bearer credential. Only a SHA-256 digest is stored on desktop.
3. Credentials are bound to a device ID and can be revoked independently.
4. LAN transport must use TLS. Android must verify/pin the desktop certificate fingerprint obtained during pairing; do not disable certificate validation.
5. Pairing and device-management endpoints must not be exposed over plain HTTP on a LAN.
6. The desktop must remain usable without a phone, and the simulator must be explicitly marked as simulated.
7. Per-category privacy permissions are enforced server-side. Revocation and history deletion clear retained phone state.

## Implemented in this branch

- `desktop/edith/server/security.py`: one-time pairing code, five-minute expiry, five-attempt lockout, per-device random token, hashed token persistence, device listing and revocation.
- `desktop/tests/test_security.py`: unit tests for pairing, expiry, attempt limit, token hashing and revocation.

## Not yet implemented / not safe to enable

- HTTPS/TLS certificate creation and lifecycle.
- Pairing HTTP endpoint and desktop QR/code UI.
- LAN binding, Android certificate pinning and Android client.
- Wiring per-device credentials into the live WebSocket server and simulator.
- Device-management UI and end-to-end LAN tests.

**Do not change the server bind address from 127.0.0.1 until TLS, certificate verification, pairing and the real-device test path are complete.**
