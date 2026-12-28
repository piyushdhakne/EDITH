# EDITH Desktop

Windows desktop command centre and the local PC endpoint used by EDITH Mobile.

## Secure phone pairing (Stage 3)

The desktop app now starts a TLS-protected LAN server on port 8765. Open
**Connection → Generate pairing QR** and scan it from the EDITH Android app
when the mobile client is available. The QR contains the PC's LAN address,
a one-time 8-digit code (120-second expiry), and the SHA-256 TLS certificate
fingerprint. The Android client must pin that fingerprint before it sends the
code or stores the returned per-device bearer credential.

- Pairing codes are single-use and limited to five attempts.
- Only SHA-256 token digests are stored in `%LOCALAPPDATA%\EDITH\pairing.json`.
- Device credentials can be revoked from the Connection screen.
- The WebSocket endpoint requires the per-device bearer credential over WSS.
- Pairing is local-network only. Keep both devices on a trusted private Wi-Fi
  network; do not port-forward the EDITH port to the public internet.
- Windows Firewall may ask whether Python/EDITH can accept private-network
  connections. Allow only on trusted private networks.

The self-signed TLS certificate and private key are stored under
`%LOCALAPPDATA%\EDITH\tls\`. Its fingerprint is displayed in the desktop
Connection screen and is included in the QR payload for Android pinning.

## Development

From PowerShell inside `EDITH\desktop` (Python 3.12):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m unittest discover -s tests -t . -v
.\.venv\Scripts\python run.py
```

The legacy fake-phone simulator is a loopback-only development tool and uses
the development token. It is not the secure Android pairing client.

## Current milestone boundary

PC-side pairing, certificate generation, WSS authentication, and device
revocation are implemented. The native Android app still needs to parse the QR,
pin the certificate fingerprint, redeem the one-time code, securely store its
per-device token, and connect over WSS. Real-phone testing is not yet complete.
