# EDITH — Personal Command Centre

EDITH is a personal Windows desktop command centre with a separate Android companion app. It is being built for one person's everyday use, not as a commercial multi-user product.

## Product goal

Create a polished, futuristic desktop interface inspired by the EDITH/JARVIS command-centre aesthetic: dark surfaces, cyan/blue holographic accents, clear live status, subtle animation, and fast navigation.

The Windows desktop is the main control centre. The Android app, EDITH Connect, supplies only the phone information the owner explicitly permits.

## Applications

- **EDITH Desktop** — Windows 11, Python and PySide6. Dashboard, device status, activity timeline, notifications, app-usage history, privacy controls, phone connection and future assistant controls.
- **EDITH Connect** — Android companion, Kotlin. Sends permitted device metadata to the desktop over the local network.

They are separate applications and communicate locally. EDITH must remain useful when the phone is disconnected.

## Personal-use design rules

- No user accounts, cloud sign-in, enterprise roles or complicated authentication flows.
- Pair the owner's phone with a simple one-time QR/PIN flow. Keep the setup understandable and quick.
- Use a basic local connection safeguard; do not build enterprise identity infrastructure.
- Keep the desktop backend local by default. Only enable local-network access when the phone connection feature is ready.
- Clearly label simulated/test data. Never present fake phone data as real.
- Give the owner straightforward controls for each data category and history retention/deletion.
- No screen mirroring, continuous screen recording, or private chat-content collection.

## AI direction

Freefall is the planned primary assistant, but it must remain optional and replaceable. The dashboard, device connection, database and core controls must work without an AI engine. Future compatible local engines should be selectable without rebuilding EDITH.

## Current build status

- Desktop foundation and local backend: implemented; Windows 11 visual verification remains outstanding.
- Stage 2.5: Windows Server 2025 CI verified with 17 tests passing and no skips. This is CI evidence, not a Windows 11 desktop test.
- Current work: improving the desktop command-centre frontend before continuing phone pairing and Android integration.
- Android companion, real phone pairing, notification sync, app-usage history and final EXE/APK packaging are still pending.

## Development principle

Build the experience in visible, usable increments. Prioritise the desktop frontend and core daily-use workflow before adding advanced infrastructure. Keep implementation proportionate to a personal project.
