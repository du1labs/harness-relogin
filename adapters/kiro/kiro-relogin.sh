#!/usr/bin/env bash
# Start Kiro's device-flow login. kiro-cli opens the sign-in tab itself.
# Optional env (Identity Center users): KIRO_IDP_URL, KIRO_REGION, KIRO_LICENSE.
set -u

LOCK="${TMPDIR:-/tmp}/harness-relogin-kiro.lock"
LOG="${TMPDIR:-/tmp}/harness-relogin-kiro.log"
TIMEOUT_SECS="${KIRO_RELOGIN_TIMEOUT:-300}"

if kiro-cli whoami >/dev/null 2>&1; then
  echo "kiro: session valid"
  exit 0
fi

# Single instance only.
if ! mkdir "$LOCK" 2>/dev/null; then
  echo "kiro: relogin already running"
  exit 0
fi
trap 'rmdir "$LOCK"' EXIT

args=(login --use-device-flow)
[ -n "${KIRO_LICENSE:-}" ] && args+=(--license "$KIRO_LICENSE")
[ -n "${KIRO_IDP_URL:-}" ] && args+=(--identity-provider "$KIRO_IDP_URL")
[ -n "${KIRO_REGION:-}" ] && args+=(--region "$KIRO_REGION")

: > "$LOG"
kiro-cli "${args[@]}" >"$LOG" 2>&1 &
LOGIN_PID=$!

for _ in $(seq 1 "$TIMEOUT_SECS"); do
  kill -0 "$LOGIN_PID" 2>/dev/null || break
  sleep 1
done
kill "$LOGIN_PID" 2>/dev/null

if kiro-cli whoami >/dev/null 2>&1; then
  echo "kiro: relogin ok"
  exit 0
fi
echo "kiro: relogin failed; see $LOG" >&2
exit 1
