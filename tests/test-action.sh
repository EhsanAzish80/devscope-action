#!/usr/bin/env bash
set -euo pipefail

fixture=$(mktemp -d)
trap 'rm -rf "$fixture"' EXIT
mkdir "$fixture/bin" "$fixture/repo"
cat > "$fixture/bin/devscope" <<'SH'
#!/usr/bin/env bash
if [[ "$1" == summary ]]; then
  cat "$MOCK_SUMMARY"
elif [[ "$1" == ci ]]; then
  printf '%s\n' "$@" > "$MOCK_CI_ARGS"
  exit "${MOCK_CI_STATUS:-0}"
else
  exit 1
fi
SH
chmod +x "$fixture/bin/devscope"

export PATH="$fixture/bin:$PATH"
export DEVSCOPE_PATH="$fixture/repo"
export GITHUB_OUTPUT="$fixture/outputs"
export MOCK_SUMMARY="$fixture/summary.json"
export MOCK_CI_ARGS="$fixture/ci-args"

cat > "$MOCK_SUMMARY" <<'JSON'
{"health":{"grade":"B","score":83.5,"risk":"Medium","onboarding":"Moderate"},"scan_time":0.2}
JSON
bash scripts/analyze.sh
grep -qx 'health=83.5' "$GITHUB_OUTPUT"
grep -qx 'grade=B' "$GITHUB_OUTPUT"
grep -qx 'risk=Medium' "$GITHUB_OUTPUT"

echo '{"health":{"grade":"B"}}' > "$MOCK_SUMMARY"
if bash scripts/analyze.sh; then
  echo 'Incomplete analysis unexpectedly passed' >&2
  exit 1
fi

export DEVSCOPE_FAIL_UNDER=B DEVSCOPE_MAX_RISK=Medium
export MOCK_CI_STATUS=2
if bash scripts/check-thresholds.sh; then
  echo 'A failed threshold unexpectedly passed' >&2
  exit 1
fi
grep -qx -- '--json' "$MOCK_CI_ARGS"
grep -qx -- '--fail-under' "$MOCK_CI_ARGS"
grep -qx -- '--max-risk' "$MOCK_CI_ARGS"

echo 'Action scripts passed.'


REVIEW_ENABLED=true NEW_GATE=true bash scripts/validate-options.sh
if REVIEW_ENABLED=false NEW_GATE=true bash scripts/validate-options.sh; then
  echo 'A new-warning gate without review unexpectedly passed' >&2
  exit 1
fi
if REVIEW_ENABLED=false COVERAGE_REPORT=coverage.xml bash scripts/validate-options.sh; then
  echo 'Coverage without review unexpectedly passed' >&2
  exit 1
fi
if COMPARE_ENABLED=tru bash scripts/validate-options.sh; then
  echo 'Invalid comparison option unexpectedly passed' >&2
  exit 1
fi
