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
      - uses: EhsanAzish80/devscope-action@v1
        id: devscope
        with:
          fail-under: B
```

The Action installs the published PyPI package. Results are available as `health`, `risk`, `onboarding`, and `grade` outputs. It posts one updated PR comment when the workflow token has write permission. PRs from forks often receive a read-only token; in that case the comment is skipped and the analysis and threshold check still run.

## Inputs

| Input | Default | Meaning |
| --- | --- | --- |
| `path` | `.` | Directory to analyze |
| `fail-under` | unset | Lowest accepted grade, A through F |
| `max-risk` | unset | Highest accepted risk label: Low, Medium, High |
| `max-onboarding` | unset | Highest accepted onboarding label: Easy, Moderate, Hard |
| `github-token` | `github.token` | Token for PR comments |
| `devscope-version` | `0.1.1` | Published PyPI version to install |

When a threshold is set, it applies to **both pull requests and pushes**. Analysis errors fail the job instead of producing a default grade. The grade is based on file layout, test-file ratio, Git activity, and hotspots. The test-file ratio is not code coverage. Read [the CLI guide](https://github.com/EhsanAzish80/Devscope#what-the-report-tells-you) before using a grade as a gate.

For a fork PR, do not switch to `pull_request_target` and execute untrusted code with a write token. If comments are essential, use a separate privileged workflow that reads an artifact from the unprivileged analysis job.

## Development

Run the shell integration checks locally:

```bash
bash tests/test-action.sh
```

The published `@v1` tag must be updated after this change merges. Until then, workflows using `@v1` keep the prior Action behavior. Once Devscope 0.2.0 is published, set `devscope-version: '0.2.0'` to receive the new report fields; the default stays on the previously published package for reproducible CI.

MIT licensed. See [LICENSE](LICENSE).
