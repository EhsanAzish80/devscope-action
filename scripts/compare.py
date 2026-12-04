"""Write one committed PR comparison to the job summary and expose its report path."""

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
            "Comparison path must be a Git repository root; subdirectory comparisons are not supported"
        )
    # Capture before writing anything so unavailable refs cannot publish a partial report.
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
        env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
    ).stdout
    directory = Path(
        tempfile.mkdtemp(
            prefix="devscope-comparison-", dir=os.environ.get("RUNNER_TEMP")
        )
    )
    report_path = directory / "comparison.md"
    report_path.write_text(report, encoding="utf-8")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
        summary.write(report + "\n")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as outputs:
        outputs.write(f"report-path={report_path}\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError):
        print(
            "PR comparison failed. Use a compare-capable Devscope commit, use a repository-root path, checkout the PR head with fetch-depth: 0, and ensure both refs are available.",
            file=sys.stderr,
        )
        raise SystemExit(1)
