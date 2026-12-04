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
      - uses: EhsanAzish80/devscope-action@v1.2.0
        id: devscope
        with:
          fail-under: B
          devscope-version: '0.2.0'
```

Action 1.2.0 is released and is also available through `@v1`. By default, the Action installs the published PyPI package. Results are available as `health`, `risk`, `onboarding`, and `grade` outputs. It posts one updated PR comment when the workflow token has write permission. PRs from forks often receive a read-only token; in that case the comment is skipped and the analysis and threshold check still run.

## Inputs

| Input | Default | Meaning |
| --- | --- | --- |
| `path` | `.` | Directory to analyze |
| `fail-under` | unset | Lowest accepted grade, A through F |
| `max-risk` | unset | Highest accepted risk label: Low, Medium, High |
| `max-onboarding` | unset | Highest accepted onboarding label: Easy, Moderate, Hard |
| `github-token` | `github.token` | Token for PR comments |
| `devscope-version` | `0.2.0` | Published PyPI version to install |
| `devscope-ref` | unset | Full upstream CLI commit SHA to install instead of the PyPI version |
| `compare` | `false` | Add an advisory comparison on `pull_request` events |
| `review` | `false` | Advanced checklist, history, new-warning gate and report artifacts |
| `fail-on-new` | `false` | Fail for new review warnings; requires `review: true` |
| `package` | unset | One repository-relative package scope for review |
| `coverage` | unset | LCOV or Cobertura report path, generated before this step |
| `coverage-commit` | unset | Coverage producer's commit; must match the PR head |
| `coverage-root` | unset | Original repository-root prefix in coverage paths |
| `artifact-name` | `devscope-review` | Review artifact name prefix (OS is appended) |

When a threshold is set, it applies to **both pull requests and pushes**. Analysis errors fail the job instead of producing a default grade. The grade is based on file layout, test-file ratio, Git activity, and hotspots. The test-file ratio is not code coverage. Read [the CLI guide](https://github.com/EhsanAzish80/Devscope#what-the-report-tells-you) before using a grade as a gate.

For a fork PR, do not switch to `pull_request_target` and execute untrusted code with a write token. If comments are essential, use a separate privileged workflow that reads an artifact from the unprivileged analysis job.

## PR comparison

Save this as `.github/workflows/devscope.yml`, or copy the complete
[example workflow](examples/pr-comparison.yml). It uses the released comparison engine.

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
      - uses: EhsanAzish80/devscope-action@v1.2.0
        id: devscope
        with:
          compare: 'true'
          devscope-version: '0.2.0'
```

The report includes count deltas and added, removed or changed review areas from
`merge-base(base.sha, head.sha)` to the PR head. It appears in both the job summary
and the existing bot comment. Positive deltas mean larger counts, not improvements;
removed review areas do not prove that a defect was fixed. The comparison is
advisory; the existing grade/risk/onboarding thresholds remain absolute gates.

`compare` defaults to `false` and is skipped outside pull requests. When enabled:

- Use CLI 0.2.0 or newer for comparison. The released Action 1.2.0 retains its
  older 0.1.1 default; set `devscope-version` as shown. The development Action
  defaults to 0.2.0.
- Check out the exact PR head with full history. Both event SHAs must be available.
  Shallow or missing history fails the comparison with a setup message.
- Set `path` to the Git repository root. Subdirectory comparisons are not supported.
- Read-only fork tokens skip the comment but retain the job summary. For summary
  only on all PRs, use the [CLI-only workflow](https://github.com/EhsanAzish80/Devscope/blob/main/examples/pr-comparison.yml).

The `comparison-report` output is the local Markdown report path, available to
later steps in the same job. It is empty when comparison is disabled or skipped.
Long comments are truncated with a pointer to the full job summary. Git activity,
symlinks, submodules and Git archive export-ignored files are excluded.

## Advanced review (development)

Advanced review requires the 0.3.0 CLI source and this development Action; it is
not included in the released Action 1.2.0 or CLI 0.2.0. The complete
[review workflow](examples/review.yml) uses exact source pins:

```yaml
name: Devscope review guidance
on: pull_request
permissions:
  contents: read
  pull-requests: write
jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.head.sha }}
          fetch-depth: 0
      # Source pins until the advanced Action and CLI are released.
      - uses: EhsanAzish80/devscope-action@2c2f8f7d7e9d873057708bc6bb42e9c49c840dc9
        with:
          devscope-ref: 68c1fa668de53f71920e263bbb1f2325cb5f44d0
          review: 'true'
          fail-on-new: 'true'
          # After generating coverage in an earlier step, optionally add:
          # coverage: coverage.info
          # coverage-commit: ${{ github.event.pull_request.head.sha }}
```

Review mode supersedes the basic comparison when both flags are enabled. It adds:

- A changed-file checklist with exact-commit source links, target-history counts,
  co-change suggestions and evidence for each warning.
- Repo-wide history hotspots, package summaries, and optional measured patch coverage.
- HTML, JSON and Markdown artifacts retained for 7 days. Download `review.html`
  for the self-contained, filterable offline report. The OS is appended to the
  artifact name; set a different `artifact-name` for repeated uses in one job.
- `review-html`, `review-json` and `new-warnings` outputs, alongside the existing
  `comparison-report` Markdown path.

Commit `.devscope.json` and an optional `.devscope-baseline.json` on the target
branch. Both snapshots use target policy, so a PR cannot disable its own gate.
`fail-on-new` is opt-in and only blocks new configured warnings; it does not
block existing or accepted warnings. Invalid Boolean values and review-only
options without `review: true` fail setup. The report and artifacts are produced
before a new-warning gate failure, allowing reviewers to inspect the evidence.
Absolute grade/risk/onboarding gates remain separate.

Generate coverage for the exact PR head before invoking the Action. When setting
`coverage`, also set `coverage-commit` to that SHA. This is a caller assertion,
not independent verification of freshness. Lines absent from the report remain
unmapped/unknown, not automatically uncovered. The initial warning rules are
configurable large source files and zero-hit added executable lines in supplied
coverage. Size, churn and co-change signals remain heuristics.

Configuration, baseline identity, package scopes, coverage mapping and onboarding
commands are explained in the [CLI feature guide](https://github.com/EhsanAzish80/Devscope/blob/68c1fa668de53f71920e263bbb1f2325cb5f44d0/README.md#review-guidance-030-development).
For repository exploration use `devscope onboard`; it displays declared commands
without executing them. Reports contain paths and metadata, not source code.

## Development

Run the shell integration checks locally:

```bash
bash tests/test-action.sh
python3 -m unittest discover -s tests -p 'test_*.py'
node --test tests/comment.test.cjs
```

Released Action 1.2.0 is available via `@v1`; CLI 0.2.0 is on PyPI. Advanced review remains source-only pending review and release. CI tests comparison, advanced report artifacts, permissive gates and a real new-warning regression gate on Ubuntu, macOS and Windows.

MIT licensed. See [LICENSE](LICENSE).
