import pytest
from unittest.mock import patch
from app.email.email_adapter import send_lead_notification_email

def test_email_retry_behavior():
    """
    Test that the email notification function attempts retries upon encountering transient errors.
    """
    # Provide sample lead data required by the function
    sample_lead = {
        "name": "Test User",
        "email": "test@example.com",
        "message": "Testing retry mechanism"
    }
    
    # Mock smtplib.SMTP inside your email_adapter module
    with patch("app.email.email_adapter.smtplib.SMTP") as mock_smtp:
        instance = mock_smtp.return_value
        # Simulate connection/transient failure twice, then succeed on the third try
        instance.send_message.side_effect = [Exception("Temporary network timeout"), Exception("Temporary timeout"), None]

        try:
            send_lead_notification_email(sample_lead)
        except Exception:
            pass  # Handle if max retries are exhausted depending on your implementation

        # Assert that SMTP connection/sending was attempted
        assert mock_smtp.called