"""The sign-in throttle must count the real client, and a forged X-Forwarded-For must not change that."""
from starlette.requests import Request

from app import config
from app.ratelimit import client_ip


def _req(xff=None, peer="10.0.0.9"):
    headers = [(b"x-forwarded-for", xff.encode())] if xff else []
    return Request({"type": "http", "headers": headers, "client": (peer, 1234)})


def test_client_ip_ignores_forged_forwarded_for(monkeypatch):
    monkeypatch.setattr(config, "TRUSTED_PROXY_HOPS", 0)
    assert client_ip(_req("1.2.3.4")) == "10.0.0.9"  # no trusted proxy: only the TCP peer counts
    monkeypatch.setattr(config, "TRUSTED_PROXY_HOPS", 1)
    assert client_ip(_req("6.6.6.6, 203.0.113.7")) == "203.0.113.7"  # a forged left entry is ignored
    assert client_ip(_req()) == "10.0.0.9"  # no header: TCP peer
    monkeypatch.setattr(config, "TRUSTED_PROXY_HOPS", 2)
    assert client_ip(_req("203.0.113.7")) == "10.0.0.9"  # chain shorter than expected: do not trust it
