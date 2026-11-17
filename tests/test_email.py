from app.email.email_adapter import send_lead_notification_email

def test_smtp():
    print("🚀 Starting standalone email adapter test...")
    
    sample_lead = {
        "full_name": "Mohammad Izaan Ahmed",
        "email": "izaan.ahmed.ml@gmail.com",
        "contact_number": "+923001234567",
        "company_name": "MoinSystems AI",
        "service_interest": "AI Automation Workflow",
        "project_summary": "Testing standalone SMTP error handling and notification dispatch."
    }
    
    success = send_lead_notification_email(sample_lead)
    
    if success:
        print("RESULT: Email sent successfully!")
    else:
        print("RESULT: Email sending failed (check the terminal logs above for the caught exception).")

if __name__ == "__main__":
    test_smtp()