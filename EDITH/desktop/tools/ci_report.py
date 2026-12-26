"""Runs all tests and writes ci_report.md from the real results."""
import os
import platform
import sys
import unittest


class Result(unittest.TextTestResult):
    def startTestRun(self):
        super().startTestRun()
        self.passed = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(test)


suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
result = unittest.TextTestRunner(resultclass=Result, verbosity=2).run(suite)
bad = result.failures + result.errors
EXPECTED = 17
REQUIRED = ("test_run_py_launches_and_serves", "test_simulator_to_dashboard")
problems = []
if result.testsRun < EXPECTED:
    problems.append(f"only {result.testsRun} tests found, expected at least {EXPECTED}")
problems += [f"required test did not pass: {name}" for name in REQUIRED
             if not any(t.id().endswith(name) for t in result.passed)]
lines = ["# EDITH test report", "",
         f"Platform: {platform.platform()}, Python {platform.python_version()}",
         f"Run: {result.testsRun}, passed: {len(result.passed)}, "
         f"failed: {len(bad)}, skipped: {len(result.skipped)}", ""]
lines += [f"- PASS {t.id()}" for t in result.passed]
lines += [f"- FAIL {t.id()}" for t, _ in bad]
lines += [f"- SKIP {t.id()}: {why}" for t, why in result.skipped]
lines += [f"- PROBLEM {p}" for p in problems]
for test, trace in bad:
    lines += ["", f"## {test.id()}", "```", trace.strip(), "```"]
lines += ["", "Qt ran offscreen. Visual layout was NOT verified."]
report = "\n".join(lines) + "\n"
open("ci_report.md", "w", encoding="utf-8").write(report)
if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
    open(summary, "a", encoding="utf-8").write(report)
# --strict is this script's own flag (unittest has none).
strict_fail = "--strict" in sys.argv and (result.skipped or problems)
sys.exit(0 if result.wasSuccessful() and not strict_fail else 1)
