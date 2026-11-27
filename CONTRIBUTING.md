# Contributing

harness-relogin is experimental. The most useful contribution is an adapter for another AI coding harness.

An adapter needs three things:
1. A **catch point** that runs when the login is expired. Hooks often do not work, because many harnesses exit before loading them. A launcher wrapper (the harness's binary-path setting) is the pattern that worked for Kiro.
2. The harness's own **login command**, started by `core/auth_opener.py`.
3. A test in `core/test_auth_opener.py` for the error text it should detect.

Keep these rules: no polling loops, no token handling, no fetching URLs. Run the tests before opening a PR.
