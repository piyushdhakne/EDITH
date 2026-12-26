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

    def test_task_defaults_to_dry_run(self):
        args = build_task_args("Summarize the open windows")
        self.assertEqual(args[:2], ["run", "--dry-run"])
        self.assertIn("--text", args)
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

    @patch("edith.ai.freefall.shutil.which", side_effect=[None, "/tools/freefall.exe"])
    def test_executable_discovery(self, _which):
        self.assertEqual(Path(find_freefall_executable()), Path("/tools/freefall.exe"))


if __name__ == "__main__":
    unittest.main()
