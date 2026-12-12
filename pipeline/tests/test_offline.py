"""The offline switch in common.fetch, and the suite's own safety settings."""
import os
from pathlib import Path

import pytest

import common

PIPELINE = Path(__file__).resolve().parent.parent


class FakeResponse:
    status_code = 200

    def __init__(self, content=b"corpo \xc3\xa9 ok"):
        self.content = content

    def raise_for_status(self):
        pass


class FakeSession:
    def __init__(self, calls):
        self.calls = calls

    def get(self, url, timeout=None):
        self.calls.append(url)
        return FakeResponse()


@pytest.fixture
def env(monkeypatch, tmp_path):
    """Temporary cache, fake session, no sleeping. Returns lists recording use."""
    cache = tmp_path / "cache"
    cache.mkdir()
    monkeypatch.setattr(common, "CACHE", cache)
    monkeypatch.setattr(common, "CACHE_TTL", 86400.0)
    monkeypatch.setattr(common, "DELAY", 0)
    sessions, sleeps = [], []
    monkeypatch.setattr(common, "session", lambda: sessions.append(1) or FakeSession(sessions))
    monkeypatch.setattr(common.time, "sleep", lambda s: sleeps.append(s))
    return {"cache": cache, "sessions": sessions, "sleeps": sleeps}


# --- offline switch on ------------------------------------------------------

def test_offline_full_url_raises_offline_error(monkeypatch, env):
    monkeypatch.setenv("RTP_OFFLINE", "1")
    with pytest.raises(common.OfflineError):
        common.fetch("https://www.rtp.pt/play/")


def test_offline_error_is_a_runtime_error():
    assert issubclass(common.OfflineError, RuntimeError)


def test_offline_message_has_full_url_and_switch_name(monkeypatch, env):
    monkeypatch.setenv("RTP_OFFLINE", "1")
    with pytest.raises(common.OfflineError) as exc:
        common.fetch("/play/p123/")
    assert "https://www.rtp.pt/play/p123/" in str(exc.value)
    assert "RTP_OFFLINE" in str(exc.value)


def test_offline_touches_no_session_no_sleep_and_writes_no_file(monkeypatch, env):
    monkeypatch.setenv("RTP_OFFLINE", "1")
    with pytest.raises(common.OfflineError):
        common.fetch("/play/p123/")
    assert env["sessions"] == []
    assert env["sleeps"] == []
    assert list(env["cache"].iterdir()) == []


def test_offline_refuses_even_when_a_fresh_cached_copy_exists(monkeypatch, env):
    monkeypatch.setenv("RTP_OFFLINE", "1")
    url = "https://www.rtp.pt/play/p123/"
    common._cache_path(url).write_bytes(b"cached page")
    with pytest.raises(common.OfflineError):
        common.fetch(url)
    with pytest.raises(common.OfflineError):
        common.fetch("/play/p123/", binary=True)


def test_switch_is_read_on_every_call(monkeypatch, env):
    monkeypatch.delenv("RTP_OFFLINE", raising=False)
    assert common.fetch("/play/a/") == "corpo é ok"   # off: works
    monkeypatch.setenv("RTP_OFFLINE", "1")                 # set after import
    with pytest.raises(common.OfflineError):
        common.fetch("/play/b/")
    monkeypatch.delenv("RTP_OFFLINE")
    assert common.fetch("/play/b/") == "corpo é ok"   # removed: works again


# --- offline switch off: behaviour unchanged (these may pass before the code exists)

@pytest.mark.parametrize("value", [None, "0", ""])
def test_switch_off_returns_text_bytes_and_fills_cache(monkeypatch, env, value):
    if value is None:
        monkeypatch.delenv("RTP_OFFLINE", raising=False)
    else:
        monkeypatch.setenv("RTP_OFFLINE", value)
    text = common.fetch("/play/t/", use_cache=False)
    assert text == "corpo é ok"
    assert list(env["cache"].iterdir()) == []
    raw = common.fetch("/play/x/", binary=True)
    assert raw == "corpo é ok".encode()
    cached = common._cache_path("https://www.rtp.pt/play/x/")
    assert cached.read_bytes() == raw


# --- the suite's own settings ------------------------------------------------

def test_suite_runs_offline_without_translation_key():
    assert os.environ["RTP_OFFLINE"] == "1"
    assert "ANTHROPIC_API_KEY" not in os.environ


def test_suite_default_fetch_is_refused():
    with pytest.raises(common.OfflineError):
        common.fetch("/play/")


# --- files the slice adds ----------------------------------------------------

def test_requirements_dev_lists_requirements_and_pytest():
    lines = (PIPELINE / "requirements-dev.txt").read_text().split()
    assert "-r" in lines or "-r requirements.txt" in (PIPELINE / "requirements-dev.txt").read_text()
    text = (PIPELINE / "requirements-dev.txt").read_text().splitlines()
    assert "-r requirements.txt" in [l.strip() for l in text]
    assert "pytest>=8" in [l.strip() for l in text]


def test_readme_has_tests_section_with_install_command_and_no_rtp_promise():
    text = (PIPELINE / "README.md").read_text(encoding="utf-8")
    assert "Tests" in [l.lstrip("# ").strip() for l in text.splitlines() if l.startswith("#")]
    assert "requirements-dev.txt" in text
    assert "python -m pytest" in text
    assert "never contact RTP" in text
