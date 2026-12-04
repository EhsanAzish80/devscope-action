#!/usr/bin/env bash
set -euo pipefail

cd "${DEVSCOPE_PATH:-.}"
report=$(mktemp)
trap 'rm -f "$report"' EXIT
devscope summary --json > "$report"

# summary --json exposes health.grade/score/risk/onboarding, not health_score.
fields=$(jq -er '
  [.health.score, .health.risk, .health.onboarding, .health.grade, .scan_time]
  | if any(.[]; . == null) then error("incomplete summary") else map(tostring) | @tsv end
' "$report")
IFS=$'\t' read -r health risk onboarding grade scan_time <<< "$fields"

{
  printf 'health=%s\n' "$health"
  printf 'risk=%s\n' "$risk"
  printf 'onboarding=%s\n' "$onboarding"
  printf 'grade=%s\n' "$grade"
  printf 'scan_time=%s\n' "$scan_time"
  printf 'compact=Devscope: %s · %s risk · %s onboarding\n' "$grade" "$risk" "$onboarding"
} >> "$GITHUB_OUTPUT"
