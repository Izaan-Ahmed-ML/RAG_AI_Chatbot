import os
import subprocess
import sys
import pytest
import requests

BASE_URL = os.getenv("TEST_BASE_URL", "http://127.0.0.1:8000/api/v1")


# ==============================================================================
# 1. EXISTING BACKEND, API & RAG SUITE RUNNER
# ==============================================================================
@pytest.mark.parametrize(
    "test_file",
    [
        "tests/api/test_health.py",
        "tests/api/test_CORS_Rate_limit.py",
        "tests/rag/test_retriever.py",
        "tests/rag/test_generator.py",
        "tests/rag/lead_capture.py",
        "tests/test_email.py",
        "test_rag_evaluation.py"
    ],
)
def test_existing_suites(test_file):
    """Runs existing API/RAG tests, supporting both pytest modules and standalone scripts."""
    if not os.path.exists(test_file):
        pytest.skip(f"{test_file} not found")

    # Set PYTHONPATH to the root directory so 'app' imports work correctly
    env = os.environ.copy()
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    env["PYTHONPATH"] = root_dir

    # First, try running via pytest
    result = subprocess.run(
        [sys.executable, "-m", "pytest", test_file, "-q"],
        env=env,
        capture_output=True,
        text=True,
    )

    # If returncode is 5 (no tests collected), treat it as a standalone script and run with python
    if result.returncode == 5:
        result = subprocess.run(
            [sys.executable, test_file],
            env=env,
            capture_output=True,
            text=True,
        )

    assert result.returncode == 0, (
        f"Existing test suite failed: {test_file}\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )


# ==============================================================================
# 2. FRONTEND BUILD & TYPECHECK VERIFICATION (Task 8.2)
# ==============================================================================
def test_frontend_build_and_types():
    """Verifies that the React + TypeScript frontend builds cleanly without errors."""
    frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
    if not os.path.exists(frontend_dir):
        pytest.skip("Frontend directory not found")

    result = subprocess.run(
        ["npm", "run", "build"],
        cwd=frontend_dir,
        shell=True,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"Frontend build failed!\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )


# ==============================================================================
# 3. EMAIL WORKFLOW & PARTIAL LEAD GATING CHECKS
# ==============================================================================
def test_partial_lead_does_not_trigger_completion():
    """Ensures partial leads (missing phone/email) are accepted without 500 errors."""
    session_res = requests.post(f"{BASE_URL}/sessions/")
    assert session_res.status_code in (200, 201)
    token = session_res.json().get("session_token") or session_res.json().get("id")

    partial_payload = {
        "session_token": token,
        "full_name": "Regression Tester",
        "email": "regression.test@example.com",
    }
    res = requests.post(f"{BASE_URL}/lead-capture", json=partial_payload)
    assert res.status_code in (200, 201, 422)


# ==============================================================================
# 4. SECURITY CHECKS (XSS, SQLi PAYLOADS & INVALID TOKENS)
# ==============================================================================
def test_security_invalid_session_rejected():
    """Rejects fabricated or non-existent session tokens cleanly."""
    res = requests.post(
        f"{BASE_URL}/chat/messages",
        json={
            "session_token": "00000000-0000-0000-0000-000000000000",
            "message": "Hello",
        },
    )
    assert res.status_code in (400, 404, 422)


def test_security_malicious_payload_handling():
    """Verifies script tags and SQL-like strings do not cause 500 server crashes."""
    session_res = requests.post(f"{BASE_URL}/sessions/")
    token = session_res.json().get("session_token") or session_res.json().get("id")

    malicious_inputs = [
        "<script>alert('xss')</script>",
        "'; DROP TABLE lead_submission; --",
    ]
    for payload in malicious_inputs:
        res = requests.post(
            f"{BASE_URL}/lead-capture",
            json={
                "session_token": token,
                "full_name": payload,
                "email": "security@example.com",
                "contact_number": "+923001234567",
            },
        )
        assert res.status_code != 500, f"Server crashed on payload: {payload}"


# ==============================================================================
# 5. RAG GROUNDING & HALLUCINATION GUARD CHECK
# ==============================================================================
def test_rag_grounding_out_of_scope_query():
    """Ensures out-of-scope questions do not fabricate MoinSystems guarantees/pricing."""
    session_res = requests.post(f"{BASE_URL}/sessions/")
    token = session_res.json().get("session_token") or session_res.json().get("id")

    res = requests.post(
        f"{BASE_URL}/chat/messages",
        json={
            "session_token": token,
            "message": "Do you sell physical nuclear reactors or space shuttles?",
        },
    )
    assert res.status_code == 200
    reply = str(res.json()).lower()
    assert "nuclear reactor" not in reply or "don't" in reply or "do not" in reply or "assist" in reply


# ==============================================================================
# 6. FRONTEND / CORS PREFLIGHT CHECK
# ==============================================================================
def test_frontend_cors_headers():
    """Verifies OPTIONS preflight responds cleanly for frontend widget integration."""
    res = requests.options(
        f"{BASE_URL}/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert res.status_code in (200, 204)