# Devscope Action

Run [Devscope](https://github.com/EhsanAzish80/Devscope) in GitHub Actions. It reports a heuristic repository grade, risk and onboarding labels, and can fail a job when a configured threshold is missed.

## Quick start

```yaml
name: Codebase review
on: [pull_request, push]
permissions:
  contents: read
  pull-requests: write
jobs:
  devscope:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: EhsanAzish80/devscope-action@ee711970e3a18ea07430ca9027f862af4311239c
        id: devscope
        with:
          fail-under: B
```

The quick start pins the merged gate fixes; the floating `@v1` tag has not yet been updated. By default, the Action installs the published PyPI package. Results are available as `health`, `risk`, `onboarding`, and `grade` outputs. It posts one updated PR comment when the workflow token has write permission. PRs from forks often receive a read-only token; in that case the comment is skipped and the analysis and threshold check still run.

## Inputs

| Input | Default | Meaning |
| --- | --- | --- |
| `path` | `.` | Directory to analyze |
| `fail-under` | unset | Lowest accepted grade, A through F |
| `max-risk` | unset | Highest accepted risk label: Low, Medium, High |
| `max-onboarding` | unset | Highest accepted onboarding label: Easy, Moderate, Hard |
| `github-token` | `github.token` | Token for PR comments |
| `devscope-version` | `0.1.1` | Published PyPI version to install |
| `devscope-ref` | unset | Full upstream CLI commit SHA to install instead of the PyPI version |
| `compare` | `false` | Add an advisory comparison on `pull_request` events |

When a threshold is set, it applies to **both pull requests and pushes**. Analysis errors fail the job instead of producing a default grade. The grade is based on file layout, test-file ratio, Git activity, and hotspots. The test-file ratio is not code coverage. Read [the CLI guide](https://github.com/EhsanAzish80/Devscope#what-the-report-tells-you) before using a grade as a gate.

For a fork PR, do not switch to `pull_request_target` and execute untrusted code with a write token. If comments are essential, use a separate privileged workflow that reads an artifact from the unprivileged analysis job.

## PR comparison

Save this as `.github/workflows/devscope.yml`, or copy the complete
[example workflow](examples/pr-comparison.yml). The Action integration commit is
pinned so the workflow can run before a new Action tag or CLI package is released.

```yaml
name: Devscope PR comparison
on: pull_request
permissions:
  contents: read
  pull-requests: write
jobs:
  devscope:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          ref: ${{ github.event.pull_request.head.sha }}
      # Pinned integration commit; @v1 does not include comparison yet.
      - uses: EhsanAzish80/devscope-action@b2058cd71ef51077b36cf1b9e84958f6d4b0a45a
        id: devscope
        with:
          compare: 'true'
          # Merged CLI commit containing compare; not an unreleased PyPI version.
          devscope-ref: d9849fddd644f98a67985115af74c74ff0a5230e
```

The report includes count deltas and added, removed or changed review areas from
`merge-base(base.sha, head.sha)` to the PR head. It appears in both the job summary
and the existing bot comment. Positive deltas mean larger counts, not improvements;
removed review areas do not prove that a defect was fixed. The comparison is
advisory; the existing grade/risk/onboarding thresholds remain absolute gates.

`compare` defaults to `false` and is skipped outside pull requests. When enabled:

- Use a compare-capable CLI. The pinned `devscope-ref` above is a verified merged
  commit; the default PyPI version `0.1.1` does not have `compare`.
- Check out the exact PR head with full history. Both event SHAs must be available.
  Shallow or missing history fails the comparison with a setup message.
- Set `path` to the Git repository root. Subdirectory comparisons are not supported.
- Read-only fork tokens skip the comment but retain the job summary. For summary
  only on all PRs, use the [CLI-only workflow](https://github.com/EhsanAzish80/Devscope/blob/main/examples/pr-comparison.yml).

The `comparison-report` output is the local Markdown report path, available to
later steps in the same job. It is empty when comparison is disabled or skipped.
Long comments are truncated with a pointer to the full job summary. Git activity,
symlinks, submodules and Git archive export-ignored files are excluded.

## Development

Run the shell integration checks locally:

```bash
bash tests/test-action.sh
python3 -m unittest discover -s tests -p 'test_*.py'
node --test tests/comment.test.cjs
```

The published `@v1` tag is unchanged. Use the pinned commits above to try the relevant behavior. Once a CLI package containing `compare` is released, you can use its `devscope-version` and omit `devscope-ref`; until then, the default remains the published `0.1.1` package. CI exercises the comparison against the pinned CLI on Ubuntu, macOS and Windows.

MIT licensed. See [LICENSE](LICENSE).
