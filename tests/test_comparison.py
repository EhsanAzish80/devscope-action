"""Checks for comparison invocation and report transport; no CLI installation needed."""

import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import types
import sys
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

    def test_review_gate_retains_reports_and_transports_options(self):
        renderer = types.ModuleType("devscope.reports")
        renderer.report_markdown = lambda data, url: "## Devscope review checklist\n"
        renderer.report_html = lambda data, url: "<!doctype html><title>Review</title>"

        def run(args, **kwargs):
            if args[0] == "git":
                return subprocess.CompletedProcess(args, 0, stdout="")
            Path(args[args.index("--output") + 1]).write_text(
                '{"new_warnings": 2}', encoding="utf-8"
            )
            return subprocess.CompletedProcess(args, 2, stdout="")

        with (
            patch.dict(
                sys.modules,
                {
                    "devscope": types.ModuleType("devscope"),
                    "devscope.reports": renderer,
                },
            ),
            patch.dict(
                os.environ,
                {
                    "DEVSCOPE_REVIEW": "true",
                    "DEVSCOPE_FAIL_ON_NEW": "true",
                    "DEVSCOPE_COVERAGE": "coverage.xml",
                    "DEVSCOPE_COVERAGE_COMMIT": "b" * 40,
                    "DEVSCOPE_PACKAGE": "packages/api",
                },
            ),
            patch.object(compare.subprocess, "run", side_effect=run) as invoke,
        ):
            compare.main()
        args = invoke.call_args_list[1].args[0]
        self.assertIn("--fail-on-new", args)
        self.assertEqual(args[args.index("--package") + 1], "packages/api")
        self.assertIn("--coverage-commit", args)
        outputs = dict(
            line.split("=", 1)
            for line in (self.root / "outputs").read_text(encoding="utf-8").splitlines()
        )
        self.assertEqual(outputs["gate-failed"], "true")
        self.assertEqual(outputs["new-warnings"], "2")
        self.assertTrue(Path(outputs["html-path"]).exists())
        self.assertTrue(Path(outputs["json-path"]).exists())
        self.assertIn(
            "review checklist", (self.root / "summary").read_text(encoding="utf-8")
        )

    def test_large_summary_is_bounded_but_report_is_complete(self):
        report = "é" * 500000
        with patch.object(
            compare.subprocess,
            "run",
            side_effect=[
                subprocess.CompletedProcess([], 0, stdout=""),
                subprocess.CompletedProcess([], 0, stdout=report),
            ],
        ):
            compare.main()
        self.assertLess((self.root / "summary").stat().st_size, 900000)
        report_path = (
            (self.root / "outputs").read_text(encoding="utf-8").strip().split("=", 1)[1]
        )
        self.assertEqual(Path(report_path).read_text(encoding="utf-8"), report)

    def test_invalid_event_refs_are_rejected(self):
        with (
            patch.dict(os.environ, {"DEVSCOPE_BASE": "--help"}),
            patch.object(compare.subprocess, "run") as run,
            self.assertRaises(ValueError),
        ):
            compare.main()
        run.assert_not_called()
