import sys
import os
import time
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))

from scrapers.utils import random_user_agent, random_delay, with_retry
from scrapers.proxy import ProxyManager


def test_random_user_agent_returns_nonempty_string():
    ua = random_user_agent()
    assert isinstance(ua, str) and len(ua) > 20


def test_random_user_agent_varies():
    # Should not always return the same value (pool has many entries)
    agents = {random_user_agent() for _ in range(20)}
    assert len(agents) > 1


def test_random_delay_respects_bounds():
    start = time.time()
    random_delay(min_s=0.01, max_s=0.05)
    elapsed = time.time() - start
    assert 0.01 <= elapsed <= 0.15  # generous upper bound for CI


def test_with_retry_returns_on_first_success():
    calls = []

    def fn():
        calls.append(1)
        return "ok"

    assert with_retry(fn, retries=3) == "ok"
    assert len(calls) == 1


def test_with_retry_retries_on_exception():
    calls = []

    def fn():
        calls.append(1)
        if len(calls) < 3:
            raise ValueError("fail")
        return "ok"

    assert with_retry(fn, retries=3, backoff_base=0.01) == "ok"
    assert len(calls) == 3


def test_with_retry_raises_after_max_retries():
    def fn():
        raise RuntimeError("always fails")

    with pytest.raises(RuntimeError):
        with_retry(fn, retries=2, backoff_base=0.01)


def test_proxy_disabled_when_no_env_vars(monkeypatch):
    monkeypatch.delenv("DECODO_PROXY_URL", raising=False)
    monkeypatch.delenv("DECODO_USERNAME", raising=False)
    monkeypatch.delenv("DECODO_PASSWORD", raising=False)
    pm = ProxyManager()
    assert pm.enabled is False
    assert pm.get_requests_proxies() is None
    assert pm.get_playwright_proxy() is None


def test_proxy_enabled_when_all_env_vars_set(monkeypatch):
    monkeypatch.setenv("DECODO_PROXY_URL", "proxy.decodo.com:10000")
    monkeypatch.setenv("DECODO_USERNAME", "user123")
    monkeypatch.setenv("DECODO_PASSWORD", "pass456")
    pm = ProxyManager()
    assert pm.enabled is True
    proxies = pm.get_requests_proxies()
    assert proxies is not None
    assert "user123" in proxies["https"]
    pw = pm.get_playwright_proxy()
    assert pw is not None
    assert pw["username"] == "user123"
