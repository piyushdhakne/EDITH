import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from edith.freefall.adapter import build_command, find_client


class FreefallAdapterTests(unittest.TestCase):
    def test_dry_run_is_default_and_has_no_target(self):
        program, args = build_command("Open Calculator")
        self.assertEqual(program, "freefall-windows")
        self.assertEqual(args, ["--text", "Open Calculator", "--mode", "dry-run"])

    def test_background_is_scoped_to_named_app(self):
        _, args = build_command("Create a new note", "background", "notepad.exe")
        self.assertEqual(args, [
            "--text", "Create a new note", "--mode", "background",
            "--private", "notepad.exe",
        ])

    def test_background_requires_target(self):
        with self.assertRaises(ValueError):
            build_command("Open settings", "background")

    def test_rejects_unknown_mode_and_empty_task(self):
        with self.assertRaises(ValueError):
            build_command("hello", "drive")
        with self.assertRaises(ValueError):
            build_command("  ")

    def test_rejects_target_for_non_background_mode(self):
        with self.assertRaises(ValueError):
            build_command("hello", "dry-run", "notepad.exe")

    def test_task_rejects_null_character(self):
        with self.assertRaises(ValueError):
            build_command("open\0calculator")

    def test_discovery_uses_path(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch("edith.freefall.adapter.shutil.which",
                       return_value=r"C:\\Freefall\\freefall-windows.exe") as which:
                self.assertEqual(find_client(), r"C:\\Freefall\\freefall-windows.exe")
                which.assert_called_once_with("freefall-windows")

    def test_discovery_uses_explicit_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            executable = Path(tmp) / "freefall-windows.exe"
            executable.write_text("test", encoding="utf-8")
            with patch.dict(os.environ, {"FREEFALL_WINDOWS_PATH": str(executable)}):
                self.assertEqual(find_client(), str(executable))

    def test_invalid_explicit_path_does_not_use_path_fallback(self):
        with patch.dict(os.environ, {"FREEFALL_WINDOWS_PATH": "/missing/freefall-windows.exe"}):
            with patch("edith.freefall.adapter.shutil.which", return_value="unexpected"):
                self.assertIsNone(find_client())


if __name__ == "__main__":
    unittest.main()
