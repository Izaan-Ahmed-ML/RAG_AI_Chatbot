import requests

BASE_URL = "http://127.0.0.1:8000/api/v1"
url = f"{BASE_URL}/chat/messages/stream"

def test_oversized_payload():
    print("=" * 60)
    print("TEST 1: Failure Case - Oversized Payload (> 1MB)")
    print("=" * 60)
    url = f"{BASE_URL}/lead-capture"
    
    # Generate a string larger than 1MB (~1.5 MB)
    oversized_summary = "A" * 1_500_000
    payload = {
        "session_token": "a0c44b2f87a02d57ada66f8133833c5224aeb7c08d14ad10e1ddf8c7170e1004",
        "full_name": "Size Limit Test",
        "email": "test@example.com",
        "contact_number": "+923001234567",
        "project_summary": oversized_summary
    }
    
    try:
        response = requests.post(url, json=payload)
        print(f"Status Code: {response.status_code}")
        print(f"Response Body: {response.text}")
        
        if response.status_code == 413:
            print("✅ SUCCESS: Oversized payload was correctly blocked by RequestSizeLimitMiddleware!\n")
        else:
            print(f"❌ UNEXPECTED: Expected status code 413, got {response.status_code}\n")
    except Exception as e:
        print(f"❌ Error during request: {e}\n")

def test_success_and_sanitization():
    print("=" * 60)
    print("TEST 2: Success Case - Valid Submission & HTML Sanitization")
    print("=" * 60)
    
    # Step A: Generate a fresh active session token from the app
    session_res = requests.post(f"{BASE_URL}/sessions/")
    if session_res.status_code not in (200, 201):
        print(f"❌ Failed to create session: {session_res.text}")
        return
    
    valid_token = session_res.json().get("session_token")
    print(f"🔑 Obtained valid session token: {valid_token}")

    # Step B: Send lead capture request with HTML injection tags
    url = f"{BASE_URL}/lead-capture"
    payload = {
        "session_token": "a0c44b2f87a02d57ada66f8133833c5224aeb7c08d14ad10e1ddf8c7170e1004",
        "full_name": "<script>alert('xss')</script> John Doe",
        "email": "john.sanitized@gmail.com",
        "contact_number": "+923001234567",
        "company_name": "<b>MoinSystems</b> Inc.",
        "project_summary": "Testing HTML entity escaping and size validation for Task 6.10."
    }

    response = requests.post(url, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response Body: {response.text}")
    
    if response.status_code in (200, 201):
        print("✅ SUCCESS: Lead successfully submitted!")
        print("💡 Check your database (`lead_submission` table) to verify that tags like <script> were safely converted to HTML entities (&lt;script&gt;)...\n")
    else:
        print(f"❌ UNEXPECTED: Lead submission failed with status {response.status_code}\n")

if __name__ == "__main__":
    test_oversized_payload()
    test_success_and_sanitization()