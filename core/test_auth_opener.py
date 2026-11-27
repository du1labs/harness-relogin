import io
import json
import sys

import auth_opener as ao


def test_detect_kiro_screenshot_error():
    msg = "Auth refresh callback failed: Internal error: You are not logged in. Please log in with `kiro-cli login`."
    assert ao.detect(msg) == "kiro"


def test_detect_claude_stop_failure():
    assert ao.detect(json.dumps({"hook_event_name": "StopFailure", "error": "authentication_failed"})) == "claude"


def test_detect_ignores_normal_text():
    assert ao.detect("rate limit reached, retry later") is None


def test_debounce(tmp_path, monkeypatch):
    monkeypatch.setattr(ao, "STATE_DIR", tmp_path)
    started = []
    monkeypatch.setattr(ao.subprocess, "Popen", lambda *a, **k: started.append(a[0]))
    assert ao.open_login("kiro") == "started"
    assert ao.open_login("kiro") == "debounced"
    assert ao.open_login("kiro", force=True) == "started"
    assert started[0][0] == "bash" and started[0][1].endswith("kiro-relogin.sh")


def test_hook_claude_triggers_login(tmp_path, monkeypatch):
    monkeypatch.setattr(ao, "STATE_DIR", tmp_path)
    monkeypatch.setattr(ao, "_notify", lambda m: None)
    monkeypatch.setattr(ao.subprocess, "Popen", lambda *a, **k: None)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"error": "authentication_failed"})))
    assert ao.main(["hook", "claude"]) == 0
    assert (tmp_path / "claude.lock").exists()


def test_hook_kiro_only_when_signed_out(tmp_path, monkeypatch):
    monkeypatch.setattr(ao, "STATE_DIR", tmp_path)
    monkeypatch.setattr(ao, "_notify", lambda m: None)
    monkeypatch.setattr(ao.subprocess, "Popen", lambda *a, **k: None)
    monkeypatch.setattr(ao, "is_logged_in", lambda h: True)
    monkeypatch.setattr(sys, "stdin", io.StringIO("{}"))
    ao.main(["hook", "kiro"])
    assert not (tmp_path / "kiro.lock").exists()
    monkeypatch.setattr(ao, "is_logged_in", lambda h: False)
    monkeypatch.setattr(sys, "stdin", io.StringIO("{}"))
    ao.main(["hook", "kiro"])
    assert (tmp_path / "kiro.lock").exists()
