#!/usr/bin/env bash
# Launcher wrapper. Point your harness's Kiro binary path at this file.
# On `kiro-cli acp` start: if logged out, start the login, wait, then start Kiro.
# Every other call (whoami, --version, ...) passes straight through. No polling.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REAL="${KIRO_REAL:-$(command -v kiro-cli)}"
RELOGIN="${HARNESS_RELOGIN_KIRO_LOGIN:-$HERE/kiro-relogin.sh}"
WAIT_SECS="${KIRO_WRAPPER_WAIT:-120}"

if [ "${1:-}" = "acp" ] && ! "$REAL" whoami >/dev/null 2>&1; then
  bash "$RELOGIN" >/dev/null 2>&1 &
  for _ in $(seq 1 "$WAIT_SECS"); do
    "$REAL" whoami >/dev/null 2>&1 && break
    sleep 1
  done
fi

exec "$REAL" "$@"
