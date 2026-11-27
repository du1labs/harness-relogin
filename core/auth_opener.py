#!/usr/bin/env python3
"""auth-opener: when an AI harness reports an expired login, start its login
flow so the sign-in page opens in the user's browser.

Gotchas:
- It never fetches URLs and never handles tokens. It only runs the vendor's own
  login CLI (e.g. `kiro-cli login`), which opens the browser itself.
- A per-harness lock (default 5 min) stops a hook storm from opening many tabs.
- Hooks must never break the harness: every hook path exits 0 and prints nothing
  to stdout (stdout of some hooks is injected into the model context).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

STATE_DIR = Path(os.environ.get("AUTH_OPENER_STATE", Path.home() / ".cache" / "auth-opener"))
DEBOUNCE_SECONDS = int(os.environ.get("AUTH_OPENER_DEBOUNCE", "300"))

# harness -> (error patterns, login command, status command or None)
# status command: exit code 0 and no "not logged in" text means signed in.
HARNESSES: dict[str, dict] = {
    "kiro": {
        "patterns": [
            r"not logged in",
            r"kiro-cli login",
            r"auth refresh callback failed",
            r"token (has )?expired.*kiro",
        ],
        "login": ["bash", os.environ.get(
            "HARNESS_RELOGIN_KIRO_LOGIN",
            str(Path(__file__).resolve().parent.parent / "adapters" / "kiro" / "kiro-relogin.sh"),
        )],
        "status": ["kiro-cli", "whoami"],
    },
    "claude": {
        "patterns": [
            r"authentication_failed",
            r"oauth token has expired",
            r"please run /login",
            r"invalid api key.*/login",
            r"authentication_error",
        ],
        "login": ["claude", "auth", "login"],
        "status": ["claude", "auth", "status"],
    },
    "codex": {
        "patterns": [r"codex login", r"refresh token (was )?(expired|revoked)", r"401 unauthorized.*codex"],
        "login": ["codex", "login"],
        "status": ["codex", "login", "status"],
    },
}


def detect(text: str) -> str | None:
    """Return the harness whose expired-login pattern matches text, else None."""
    low = text.lower()
    for name, cfg in HARNESSES.items():
        if any(re.search(p, low) for p in cfg["patterns"]):
            return name
    return None


def is_logged_in(harness: str) -> bool | None:
    """True/False from the harness status command, None if it cannot be checked."""
    cmd = HARNESSES[harness].get("status")
    if not cmd:
        return None
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (r.stdout + r.stderr).lower()
    if r.returncode != 0 or "not logged in" in out or '"loggedin": false' in out:
        return False
    return True


def _locked(harness: str) -> bool:
    lock = STATE_DIR / f"{harness}.lock"
    try:
        return time.time() - lock.stat().st_mtime < DEBOUNCE_SECONDS
    except FileNotFoundError:
        return False


def _touch_lock(harness: str) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    (STATE_DIR / f"{harness}.lock").touch()


def open_login(harness: str, force: bool = False) -> str:
    """Start the harness login flow. Returns 'started', 'debounced' or 'failed'."""
    if not force and _locked(harness):
        return "debounced"
    cmd = HARNESSES[harness]["login"]
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    try:
        log = open(STATE_DIR / f"{harness}.log", "ab")
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
    except OSError:
        return "failed"
    _touch_lock(harness)
    return "started"


def _notify(msg: str) -> None:
    try:
        subprocess.run(
            ["osascript", "-e", f'display notification {json.dumps(msg)} with title "auth-opener"'],
            timeout=5, capture_output=True,
        )
    except (OSError, subprocess.TimeoutExpired):
        pass


def handle_expired(harness: str, force: bool = False) -> str:
    result = open_login(harness, force)
    if result == "started":
        _notify(f"{harness} login expired. Opening sign-in in your browser.")
    return result


def cmd_hook(args: argparse.Namespace) -> int:
    """Claude Code StopFailure / Kiro userPromptSubmit hook. Always exits 0, silent."""
    try:
        raw = sys.stdin.read()
        try:
            payload = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            payload = {}
        text = json.dumps(payload) if payload else raw
        if args.harness == "claude":
            # StopFailure carries an error type; match it or any error text.
            if detect(text) == "claude":
                handle_expired("claude")
        elif args.harness == "kiro":
            # Kiro has no failure hook: probe status on prompt submit instead.
            if is_logged_in("kiro") is False:
                handle_expired("kiro")
    except Exception:
        pass
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    """Read text on stdin (a log line or error message). Print the harness found."""
    text = sys.stdin.read()
    h = detect(text)
    if not h:
        return 1
    print(h)
    if not args.dry_run:
        handle_expired(h)
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    """Poll status commands; open login when a harness reports signed out."""
    while True:
        for h in args.harness or HARNESSES:
            if is_logged_in(h) is False:
                handle_expired(h)
        if args.once:
            return 0
        time.sleep(args.interval)


def cmd_open(args: argparse.Namespace) -> int:
    print(open_login(args.harness, force=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="auth-opener")
    sub = p.add_subparsers(dest="cmd", required=True)

    h = sub.add_parser("hook", help="hook entry point (reads JSON on stdin)")
    h.add_argument("harness", choices=["claude", "kiro"])
    h.set_defaults(fn=cmd_hook)

    s = sub.add_parser("scan", help="detect expired login in text on stdin")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_scan)

    w = sub.add_parser("watch", help="poll login status (for launchd)")
    w.add_argument("--harness", action="append", choices=list(HARNESSES))
    w.add_argument("--interval", type=int, default=60)
    w.add_argument("--once", action="store_true")
    w.set_defaults(fn=cmd_watch)

    o = sub.add_parser("open", help="start login now, ignoring the lock")
    o.add_argument("harness", choices=list(HARNESSES))
    o.set_defaults(fn=cmd_open)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
