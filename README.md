# harness-relogin

When an AI coding harness says your login expired, this gets you signed back in with no manual steps. It runs the tool's own login command. It stores no tokens and calls no APIs of its own.

**Status: experimental.** Made for personal use first; use it only if you accept the risk below.

## How it catches expiry

Hooks cannot catch every case. Kiro exits with "Not logged in" before it loads any hook, and T3 fails with "Provider session failed to open" before it sends your prompt. So each harness uses the catch point that works for it. Nothing polls in the background.

| Harness | Catch point | Status |
|---|---|---|
| Claude Code | `StopFailure` hook (`adapters/claude`) | installed; not yet seen firing on a real failure |
| Kiro in T3 (or any harness with a binary-path setting) | launcher wrapper (`adapters/kiro/kiro-cli-wrapper.sh`) | works |
| Kiro CLI run directly | none (blocked while logged out) | not covered |
| Codex, OpenCode, Command Code | wrapper, same pattern | planned |

## Layout

    core/        auth_opener.py (detect + start login, 5 min lock per harness), tests
    adapters/    claude/ hook snippet, kiro/ relogin script + launcher wrapper
    extension/   optional unpacked browser extension (Chrome/Edge) that confirms the sign-in page
    docs/

## Install

**Claude Code**: merge `adapters/claude/settings-snippet.json` into `~/.claude/settings.json` (set the absolute path).

**Kiro in T3**: set the Kiro provider's binary path to the absolute path of `adapters/kiro/kiro-cli-wrapper.sh` (T3 settings: `providerInstances.kiro.config.binaryPath`). Do not name or place the wrapper as `kiro-cli` on your PATH, or it will call itself. Identity Center users can export `KIRO_IDP_URL`, `KIRO_REGION`, `KIRO_LICENSE` for the login script.

**Extension (optional)**: open `chrome://extensions` (or `edge://extensions`), turn on Developer mode, choose "Load unpacked", and pick the `extension/` folder. Then open its options page to turn it on.

## Risk

Auto-confirming the device code skips the check that the code is yours. A fake page could send you a code that is not yours, and the extension would approve it.

- The extension is **off by default**.
- Set an **expected code** in its options to keep the check; it then clicks only when the page shows that code.
- Never point the wrapper or the hook at a login command you did not write or trust.

## Develop

    python3 -m pytest core        # or run core/test_auth_opener.py functions directly
    python3 core/auth_opener.py scan --dry-run <<< "You are not logged in. Please log in with kiro-cli login"

State and login logs live in `~/.cache/auth-opener/`. Debounce: `AUTH_OPENER_DEBOUNCE` seconds.
