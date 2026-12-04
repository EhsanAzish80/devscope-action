#!/usr/bin/env bash
set -euo pipefail
for flag in "${REVIEW_ENABLED:-false}" "${COMPARE_ENABLED:-false}" "${NEW_GATE:-false}"; do
  if [[ "$flag" != true && "$flag" != false ]]; then
    echo 'review, compare and fail-on-new accept only true or false' >&2
    exit 1
  fi
done
if [[ "${NEW_GATE:-false}" == true && "${REVIEW_ENABLED:-false}" != true ]]; then
  echo 'fail-on-new requires review: true' >&2
  exit 1
fi
if [[ -n "${PACKAGE_SCOPE:-}${COVERAGE_REPORT:-}" && "${REVIEW_ENABLED:-false}" != true ]]; then
  echo 'package and coverage inputs require review: true' >&2
  exit 1
fi
