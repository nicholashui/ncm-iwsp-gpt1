"""SSRF, allowlist, and redirect checks. No socket is opened."""

from ncm_iwsp_gpt1.tools.fetch_url import FixtureFetchBackend, execute_fetch_url, validate_url_safety


def test_blocked_targets_do_not_call_the_backend():
    backend = FixtureFetchBackend({})
    samples = [
        "http://127.0.0.1/secret",
        "http://[::1]/secret",
        "http://169.254.169.254/latest",
        "http://10.1.1.1/",
        "http://localhost/admin",
        "file:///etc/passwd",
        "ftp://example.test/a",
        "http://user:pass@example.test/hidden",
        "http://2130706433/",
    ]
    for url in samples:
        result = execute_fetch_url(url, backend, allowed=[url])
        assert result["status"] == "blocked", url
        assert result["extracted_text"] == ""
    assert backend.urls == []


def test_public_url_must_be_allowlisted_and_redirects_are_rechecked():
    assert validate_url_safety("https://example.test/a")[0] is True
    backend = FixtureFetchBackend(
        {
            "https://example.test/a": {
                "status": "ok",
                "url": "https://example.test/a",
                "title": "A",
                "extracted_text": "hello",
            },
            "https://example.test/go": {
                "status": "ok",
                "redirect_to": "http://127.0.0.1/admin",
                "extracted_text": "secret",
            },
        }
    )
    blocked = execute_fetch_url("https://example.test/a", backend, allowed=[])
    assert blocked["status"] == "blocked"
    assert blocked["error"] == "not allowlisted"
    ok = execute_fetch_url("https://example.test/a", backend, allowed=["https://example.test/a"])
    assert ok["status"] == "ok"
    assert ok["extracted_text"] == "hello"
    redirected = execute_fetch_url(
        "https://example.test/go",
        backend,
        allowed=["https://example.test/go"],
    )
    assert redirected["status"] == "blocked"
    assert "127.0.0.1" not in backend.urls
    assert "secret" not in redirected["extracted_text"]
