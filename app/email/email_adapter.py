import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

load_dotenv(override=True)
def send_lead_notification_email(lead_data: dict) -> bool:
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", 587))
    
    # Check both potential key names
    smtp_user = os.getenv("SMTP_USERNAME") or os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")
    smtp_from = smtp_user
    smtp_to = os.getenv("LEAD_EMAIL_TO") or os.getenv("SMTP_TO", "izaan.ahmed.ml@gmail.com")

    print(f"📧 [DEBUG] Attempting SMTP send -> User: {smtp_user}, Pass present: {bool(smtp_password)}")

    if not smtp_user or not smtp_password:
        print("⚠️ SMTP Error: Missing username or password configuration.")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"🚀 New Lead Captured: {lead_data.get('full_name', 'Client')}"
        msg["From"] = smtp_from
        msg["To"] = smtp_to

        html_content = f"""
        <html>
          <body>
            <h2>New Lead Captured</h2>
            <p>Name: {lead_data.get('full_name')}</p>
            <p>Email: {lead_data.get('email')}</p>
            <p>Phone: {lead_data.get('contact_number')}</p>
          </body>
        </html>
        """
        msg.attach(MIMEText(html_content, "html"))

        context = ssl.create_default_context()  # 👈 Create the default secure context

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls(context=context)    # 👈 Pass context here for port 587
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_from, smtp_to, msg.as_string())
            
        print(f"✅ Lead notification email successfully sent to {smtp_to}")
        return True

    except Exception as e:
        print(f"❌ SMTP Error: {e}")
        return False

    except smtplib.SMTPAuthenticationError as e:
        print(f"❌ SMTP Authentication Error: Invalid email username or app password. (Details: {e})")
        return False
    except smtplib.SMTPConnectError as e:
        print(f"❌ SMTP Connection Error: Could not connect to the server. (Details: {e})")
        return False
    except smtplib.SMTPServerDisconnected as e:
        print(f"❌ SMTP Server Disconnected: The server dropped the connection unexpectedly, often due to invalid credentials or security policies. (Details: {e})")
        return False
    except Exception as e:
        print(f"❌ Unexpected SMTP Error [{type(e).__name__}]: {e}")
        return False