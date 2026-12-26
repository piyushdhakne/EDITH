# Stage 2.5 test report (TEMPLATE: fill from a real run only)

Run link: ____   Commit: ____   Date: ____
Runner: ____   Python: ____
Run: __  Passed: __  Failed: __  Skipped: __

| Check | Test | Result |
|---|---|---|
| Backend startup, desktop starts offscreen | test_run_py_launches_and_serves | |
| Registration, 56% to 55%, reconnect, disconnect, UI stall | test_simulator_to_dashboard | |
| WebSocket, authentication | test_startup_auth_websocket_disconnect | |
| Silent device timeout | test_silent_device_times_out | |

Longest UI stall (ms): ____

## Not covered
Visual GUI check on Windows 11: NOT DONE. Wi-Fi / real phone: NOT DONE.
