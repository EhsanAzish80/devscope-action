#!/usr/bin/env bash
set -euo pipefail

args=()
[[ -z "${DEVSCOPE_FAIL_UNDER:-}" ]] || args+=(--fail-under "$DEVSCOPE_FAIL_UNDER")
[[ -z "${DEVSCOPE_MAX_RISK:-}" ]] || args+=(--max-risk "$DEVSCOPE_MAX_RISK")
[[ -z "${DEVSCOPE_MAX_ONBOARDING:-}" ]] || args+=(--max-onboarding "$DEVSCOPE_MAX_ONBOARDING")

devscope ci "${DEVSCOPE_PATH:-.}" --json "${args[@]}"
