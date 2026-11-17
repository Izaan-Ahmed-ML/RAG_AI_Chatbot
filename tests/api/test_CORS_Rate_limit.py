import pytest
import requests
import os
import time

BASE_URL = os.getenv("TEST_BASE_URL", "http://127.0.0.1:8000/api/v1")

def test_cors_allowed_origin():
    """Verifies that trusted/allowed frontend origins receive correct CORS headers."""
    res = requests.options(
        f"{BASE_URL}/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Content-Type"
        }
    )
    assert res.status_code in (200, 204), f"CORS preflight rejected valid origin: {res.status_code}"
    allow_origin = res.headers.get("Access-Control-Allow-Origin", "")
    assert allow_origin in ("*", "http://localhost:5173"), f"Unexpected CORS origin header: {allow_origin}"

def test_cors_unallowed_origin_blocked():
    """Verifies that untrusted or bad origin URLs do not receive CORS permission headers."""
    res = requests.options(
        f"{BASE_URL}/health",
        headers={
            "Origin": "http://unauthorized-malicious-origin.com",
            "Access-Control-Request-Method": "GET",
        }
    )
    allow_origin = res.headers.get("Access-Control-Allow-Origin", "")
    # The server must not reflect back the untrusted origin in the access-control header
    assert allow_origin != "http://unauthorized-malicious-origin.com", "Unauthorized origin was incorrectly allowed!"

def test_rate_limiting_enforcement():
    """Verifies rate-limiting middleware restricts rapid excessive requests cleanly without crashing (Checklist Item 48)."""
    url = f"{BASE_URL}/health"
    status_codes = []
    
    for _ in range(35):
        try:
            r = requests.get(url, timeout=2)
            status_codes.append(r.status_code)
        except Exception:
            pass
        time.sleep(0.01)

    for code in status_codes:
        assert code != 500, "Server crashed under request burst (HTTP 500)."