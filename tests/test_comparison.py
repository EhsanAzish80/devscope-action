"""Checks for comparison invocation and report transport; no CLI installation needed."""

import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "compare", Path(__file__).parents[1] / "scripts/compare.py"
)
compare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.env = patch.dict(
            os.environ,
            {
                "DEVSCOPE_PATH": str(self.root),
                "DEVSCOPE_BASE": "a" * 40,
                "DEVSCOPE_HEAD": "b" * 40,
                "RUNNER_TEMP": str(self.root),
                "GITHUB_STEP_SUMMARY": str(self.root / "summary"),
                "GITHUB_OUTPUT": str(self.root / "outputs"),
            },
        )
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.directory.cleanup)

    def test_explicit_refs_and_report_output(self):
        report = "## Devscope PR comparison\n\n| Lines | 1 | 3 | +2 |\n"
        with patch.object(
            compare.subprocess,
            "run",
            side_effect=[
                subprocess.CompletedProcess([], 0, stdout=""),
                subprocess.CompletedProcess([], 0, stdout=report),
            ],
        ) as run:
            compare.main()
        args = run.call_args_list[1].args[0]
        self.assertEqual(
            args,
            [
                "devscope",
                "compare",
                str(self.root.resolve()),
                "--base",
                "a" * 40,
                "--head",
                "b" * 40,
                "--format",
                "markdown",
            ],
        )
        report_path = (
            (self.root / "outputs").read_text(encoding="utf-8").strip().split("=", 1)[1]
        )
        self.assertEqual(Path(report_path).read_text(encoding="utf-8"), report)
        self.assertEqual(
            (self.root / "summary").read_text(encoding="utf-8"), report + "\n"
        )

    def test_missing_history_does_not_publish_partial_report(self):
        with (
            patch.object(
                compare.subprocess,
                "run",
                side_effect=[
                    subprocess.CompletedProcess([], 0, stdout=""),
                    subprocess.CalledProcessError(1, "devscope", stderr="missing refs"),
                ],
            ),
            self.assertRaises(subprocess.CalledProcessError),
        ):
            compare.main()
        self.assertFalse((self.root / "outputs").exists())
        self.assertFalse((self.root / "summary").exists())

    def test_subdirectory_is_rejected(self):
        with (
            patch.object(
                compare.subprocess,
                "run",
                return_value=subprocess.CompletedProcess([], 0, stdout="src/"),
            ) as run,
            self.assertRaisesRegex(ValueError, "repository root"),
        ):
            compare.main()
        self.assertEqual(run.call_count, 1)

    def test_invalid_event_refs_are_rejected(self):
        with (
            patch.dict(os.environ, {"DEVSCOPE_BASE": "--help"}),
            patch.object(compare.subprocess, "run") as run,
            self.assertRaises(ValueError),
        ):
            compare.main()
        run.assert_not_called()
