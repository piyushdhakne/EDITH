Sandbox run (Linux), not a Windows result.

# EDITH test report

Platform: Linux-6.18.44-fc-v5705-x86_64-with-glibc2.39, Python 3.12.3
Run: 17, passed: 13, failed: 0, skipped: 4

- PASS tests.test_core.CoreTests.test_bad_types_ignored
- PASS tests.test_core.CoreTests.test_clear_removes_phone_state
- PASS tests.test_core.CoreTests.test_duplicate_event
- PASS tests.test_core.CoreTests.test_offline_keeps_values_and_rejects_old
- PASS tests.test_core.CoreTests.test_reconnect_after_phone_clock_change
- PASS tests.test_core.CoreTests.test_unavailable_is_not_zero
- PASS tests.test_stage2.Stage2Tests.test_device_id_must_match_credentials
- PASS tests.test_stage2.Stage2Tests.test_flow_storage_duplicate_disconnect
- PASS tests.test_stage2.Stage2Tests.test_invalid_messages
- PASS tests.test_stage2.Stage2Tests.test_new_and_unknown_fields
- PASS tests.test_stage2.Stage2Tests.test_permission_off_drops_data
- PASS tests.test_stage2.Stage2Tests.test_revoke_clears_and_reset_forces_reconnect
- PASS tests.test_stage2.Stage2Tests.test_simulator_commands
- SKIP tests.test_integration.IntegrationTests.test_run_py_launches_and_serves: PySide6/FastAPI/Uvicorn/websockets not installed
- SKIP tests.test_integration.IntegrationTests.test_simulator_to_dashboard: PySide6/FastAPI/Uvicorn/websockets not installed
- SKIP tests.test_server.ServerTests.test_silent_device_times_out: fastapi/httpx not installed
- SKIP tests.test_server.ServerTests.test_startup_auth_websocket_disconnect: fastapi/httpx not installed
- PROBLEM required test did not pass: test_run_py_launches_and_serves
- PROBLEM required test did not pass: test_simulator_to_dashboard

Qt ran offscreen. Visual layout was NOT verified.
