"""Generate committed comparisons/reviews before optional comments and gates."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def main():
    base = os.environ.get("DEVSCOPE_BASE", "")
    head = os.environ.get("DEVSCOPE_HEAD", "")
    if not all(re.fullmatch(r"[0-9a-fA-F]{40}", ref) for ref in (base, head)):
        raise ValueError(
            "Comparison requires the pull request's full base and head commit SHAs"
        )
    path = Path(os.environ.get("DEVSCOPE_PATH", ".")).resolve()
    prefix = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "--show-prefix"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if prefix:
        raise ValueError(
            "Comparison path must be a Git repository root; use package input for review subdirectories"
        )
    directory = Path(
        tempfile.mkdtemp(
            prefix="devscope-comparison-", dir=os.environ.get("RUNNER_TEMP")
        )
    )
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    outputs = {}
    if os.environ.get("DEVSCOPE_REVIEW") == "true":
        from devscope.reports import report_html, report_markdown

        json_path = directory / "review.json"
        args = [
            "devscope",
            "review",
            str(path),
            "--base",
            base,
            "--head",
            head,
            "--format",
            "json",
            "--output",
            str(json_path),
        ]
        for env_name, option in (
            ("DEVSCOPE_PACKAGE", "--package"),
            ("DEVSCOPE_COVERAGE", "--coverage"),
            ("DEVSCOPE_COVERAGE_COMMIT", "--coverage-commit"),
            ("DEVSCOPE_COVERAGE_ROOT", "--coverage-root"),
        ):
            if os.environ.get(env_name):
                args += [option, os.environ[env_name]]
        gated = os.environ.get("DEVSCOPE_FAIL_ON_NEW") == "true"
        if gated:
            args.append("--fail-on-new")
        process = subprocess.run(
            args, capture_output=True, text=True, encoding="utf-8", env=environment
        )
        if (
            process.returncode not in ((0, 2) if gated else (0,))
            or not json_path.exists()
        ):
            raise subprocess.CalledProcessError(
                process.returncode or 1, args, stderr=process.stderr
            )
        data = json.loads(json_path.read_text(encoding="utf-8"))
        repo_url = os.environ.get("DEVSCOPE_REPO_URL")
        report = report_markdown(data, repo_url)
        html_path = directory / "review.html"
        html_path.write_text(report_html(data, repo_url), encoding="utf-8")
        outputs.update(
            {
                "json-path": str(json_path),
                "html-path": str(html_path),
                "artifacts-dir": str(directory),
                "new-warnings": str(data["new_warnings"]),
                "gate-failed": str(process.returncode == 2).lower(),
            }
        )
    else:
        report = subprocess.run(
            [
                "devscope",
                "compare",
                str(path),
                "--base",
                base,
                "--head",
                head,
                "--format",
                "markdown",
            ],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=environment,
        ).stdout
    report_path = directory / "comparison.md"
    report_path.write_text(report, encoding="utf-8")
    outputs["report-path"] = str(report_path)
    summary_text = report
    if len(report.encode("utf-8")) > 900000:
        summary_text = (
            report.encode("utf-8")[:750000].decode("utf-8", errors="ignore")
            + "\n\nReport truncated; full Markdown is available through the comparison-report output.\n"
        )
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
        summary.write(summary_text + "\n")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output_file:
        for name, value in outputs.items():
            output_file.write(f"{name}={value}\n")


if __name__ == "__main__":
    try:
        main()
    except (
        ImportError,
        ValueError,
        OSError,
        subprocess.CalledProcessError,
        KeyError,
    ) as error:
        print(
            "Devscope reporting failed. Use a CLI supporting the selected mode, a repository-root path, full Git history, and valid PR refs. Coverage requires a matching coverage-commit.",
            file=sys.stderr,
        )
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            print(error.stderr.replace("::", ": :"), file=sys.stderr)
        raise SystemExit(1)
