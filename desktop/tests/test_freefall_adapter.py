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

    def test_discovery_uses_path(self):
        with patch("edith.freefall.adapter.shutil.which", return_value=r"C:\Freefall\freefall-windows.exe") as which:
            self.assertEqual(find_client(), r"C:\Freefall\freefall-windows.exe")
            which.assert_called_once_with("freefall-windows")


if __name__ == "__main__":
    unittest.main()
