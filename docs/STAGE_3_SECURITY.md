# Stage 3 — secure phone pairing

Status: implementation started on branch stage3-secure-pairing. LAN access remains disabled.

## Security requirements

1. A desktop-generated pairing code is single-use, expires after five minutes, and is rate-limited.
2. Each phone receives its own high-entropy bearer credential. Only a SHA-256 digest is stored on desktop.
3. Credentials are bound to a device ID and can be revoked independently.
4. LAN transport must use TLS. Android must verify/pin the desktop public-key fingerprint obtained through a trusted pairing flow; do not disable certificate validation.
5. Pairing and device-management endpoints must not be exposed over plain HTTP on a LAN.
6. The desktop must remain usable without a phone, and the simulator must be explicitly marked as simulated.
7. Per-category privacy permissions are enforced server-side. Revocation and history deletion clear retained phone state.

## Implemented in this branch

- desktop/edith/server/security.py: one-time pairing code, five-minute expiry, five-attempt lockout, per-device random token, hashed token persistence, device listing and revocation.
- Pairing codes are now ten characters from a 31-symbol alphabet (about 49.5 bits of entropy).
- Existing device IDs cannot silently overwrite credentials; an explicit revoke/remove flow is required.
- Revoked credentials fail authentication without returning the revoked device ID.
- desktop/tests/test_security.py: regression tests for code length, expiry, attempt limit, token hashing, revocation, duplicate IDs and malformed codes.

## Important implementation constraints

- Device tokens are generated with 256 bits of randomness. A fast SHA-256 digest is appropriate for these machine-generated secrets; slow password KDFs such as bcrypt/Argon2 are intended for low-entropy human passwords and are not needed for this token format.
- Database uses SQLite with check_same_thread=True. DeviceAuthManager methods that read or write it must execute on the database-owning Qt thread. Do not call it directly from Uvicorn's event-loop thread. The live server auth callback must be made async and marshalled through the existing Qt Bridge, or use a dedicated database connection with an explicit transaction/locking design.
- Revoking a credential must also close any currently authenticated WebSocket session. Checking the token only at handshake is insufficient.
- Pairing attempt counters are currently in memory and reset when the desktop restarts. This is acceptable only while pairing codes themselves are also ephemeral and regenerated; before production, add a cooldown/rate-limit policy that cannot be bypassed by repeatedly requesting new codes.
- WebSocket hello must continue to require the device_id authenticated by the credential. The current Session implementation enforces this.

## Not yet implemented / not safe to enable

- HTTPS/TLS certificate creation, secure private-key storage and certificate rotation.
- Pairing HTTP endpoint and desktop QR/code UI.
- LAN binding, Android certificate pinning and Android client.
- Wiring per-device credentials into the live WebSocket server and simulator.
- Device-management UI, active-session revocation and end-to-end LAN tests.
- Windows 11 desktop verification and physical Android-device verification.

**Do not change the server bind address from 127.0.0.1 until TLS, certificate verification, pairing, session revocation and the real-device test path are complete.**
