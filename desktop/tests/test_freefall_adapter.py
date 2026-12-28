import unittest
from pathlib import Path
from unittest.mock import patch

from edith.ai.freefall import (
    MAX_PROMPT_LENGTH, build_doctor_args, build_task_args,
    find_freefall_executable,
)


class FreefallAdapterTests(unittest.TestCase):
    def test_doctor_command_is_readiness_check(self):
        self.assertEqual(build_doctor_args(), ["doctor"])
        self.assertEqual(build_doctor_args("C:/Freefall/freefall-windows.exe"), ["--help"])

    def test_task_defaults_to_dry_run(self):
        args = build_task_args("Summarize the open windows")
        self.assertEqual(args[:2], ["run", "--dry-run"])
        self.assertIn("--text", args)
        self.assertNotIn("--live", args)

    def test_windows_preview_uses_documented_command_shape_and_stays_dry_run(self):
        args = build_task_args("Summarize my screen", executable="C:/Freefall/freefall-windows.exe")
        self.assertEqual(args, ["--text", "Summarize my screen"])
        self.assertNotIn("--live", args)

    def test_windows_preview_uses_configured_brain_model(self):
        with self.assertRaises(ValueError):
            build_task_args("Hello", "ollama:qwen2.5vl:7b",
                            executable="C:/Freefall/freefall-windows.exe")

    def test_background_control_is_scoped_to_named_app_and_explicitly_confirmed(self):
        executable = "C:/Freefall/freefall-windows.exe"
        with self.assertRaises(ValueError):
            build_task_args("Open settings", executable=executable,
                            mode="background", private_app="notepad.exe")
        args = build_task_args(
            "Open settings", executable=executable, mode="background",
            private_app="notepad.exe", allow_background=True)
        self.assertEqual(args, [
            "--text", "Open settings", "--mode", "background",
            "--private", "notepad.exe",
        ])
        self.assertNotIn("--live", args)

    def test_guide_mode_never_enables_actions(self):
        args = build_task_args(
            "Point out the save button",
            executable="C:/Freefall/freefall-windows.exe", mode="guide")
        self.assertEqual(args, ["--text", "Point out the save button", "--mode", "guide"])
        self.assertNotIn("--live", args)

    def test_provider_is_passed_as_one_value(self):
        args = build_task_args("Explain this screen", "ollama:qwen2.5vl:7b")
        self.assertEqual(args[-2:], ["--provider", "ollama:qwen2.5vl:7b"])

    def test_empty_or_oversized_prompts_are_rejected(self):
        with self.assertRaises(ValueError):
            build_task_args("  ")
        with self.assertRaises(ValueError):
            build_task_args("x" * (MAX_PROMPT_LENGTH + 1))

    def test_provider_with_whitespace_is_rejected(self):
        with self.assertRaises(ValueError):
            build_task_args("hello", "ollama:some model")

    @patch("edith.ai.freefall.shutil.which", side_effect=[None, None, None, "/tools/freefall.exe"])
    def test_executable_discovery(self, _which):
        self.assertEqual(Path(find_freefall_executable()), Path("/tools/freefall.exe"))


if __name__ == "__main__":
    unittest.main()
