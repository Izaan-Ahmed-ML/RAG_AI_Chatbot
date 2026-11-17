import pytest
import requests
import os

BASE_URL = os.getenv("TEST_BASE_URL", "http://127.0.0.1:8000/api/v1")

def test_lead_capture_flow():
    """Verifies high-intent lead capture session creation and submission (Checklist Item 46)."""
    # Step 1: Create session
    session_res = requests.post(f"{BASE_URL}/sessions/")
    assert session_res.status_code in (200, 201), f"Failed to create session: {session_res.text}"
    data = session_res.json()
    token = data.get("session_token") or data.get("id")
    assert token is not None, "Session token missing from response"

    # Step 2: Submit lead details
    lead_payload = {
        "session_token": token,
        "full_name": "Mohammad Izaan Ahmed",
        "email": "izaan.ahmed.ml@gmail.com",
        "contact_number": "+923001234567",
        "company_name": "MoinSystems AI",
        "service_interest": "AI Automation Workflow",
        "project_summary": "Automated pipeline verification for lead capture testing."
    }
    
    lead_res = requests.post(f"{BASE_URL}/lead-capture", json=lead_payload)
    # Accept both 200 OK and 201 Created
    assert lead_res.status_code in (200, 201), f"Lead capture failed: {lead_res.text}"
    res_json = lead_res.json()
    assert res_json.get("status") == "success" or "lead" in str(res_json).lower(), "Lead response indicates failure."