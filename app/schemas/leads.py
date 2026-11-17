import html
import re
from typing import Optional
from pydantic import BaseModel, Field, EmailStr, field_validator

EMAIL_REGEX = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"

class LeadCaptureRequest(BaseModel):
    print("checkpoint 2")
    session_token: str = Field(
        ...,
        description="The active session token linking the lead to their chat history"
    )
    full_name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Visitor's full name",
        examples=["Jane Doe"]
    )
    email: Optional[EmailStr] = Field(
     default=None,
        description="Visitor's contact email address",
        examples=["jane.doe@example.com"]
    )
    contact_number: Optional[str] = Field(
        default=None,   
        min_length=7,
        max_length=30,
        description="Visitor's phone or contact number",
        examples=["+15551234567"]
    )
    company_name: Optional[str] = Field(None, max_length=100)
    service_interest: Optional[str] = Field(None, max_length=100)
    budget_range: Optional[str] = Field(None, max_length=50)
    timeline: Optional[str] = Field(None, max_length=50)
    project_summary: Optional[str] = Field(None, max_length=1000)
    print("checkpoint 3")
    # 1. Input Sanitization & HTML Escaping for text fields
    @field_validator(
        "full_name", 
        "company_name", 
        "service_interest", 
        "budget_range", 
        "timeline", 
        "project_summary", 
        mode="before"
    )
    @classmethod
    def sanitize_and_escape(cls, v):
        if isinstance(v, str):
            # Strip extra spaces and escape HTML entities to prevent template injection / XSS
            return html.escape(v.strip())
        return v

    # 2. Existing Email Validation
    @field_validator("email")
    @classmethod
    def validate_email_format(cls, v):
        # 🔥 Add this check so None values pass through safely instead of crashing
        if not v or not isinstance(v, str) or not v.strip():
            return None
            
        v = v.strip().lower()
        # Reject common dummy placeholders
        invalid_domains = ["test.com", "example.com", "fake.com", "placeholder.com"]
        domain = v.split("@")[-1] if "@" in v else ""
        if domain in invalid_domains:
            raise ValueError("Please provide a valid, non-placeholder email address.")
        if not re.match(EMAIL_REGEX, v):
            raise ValueError("Invalid email format.")
        return v
    # 3. Existing Contact Number Validation
    @field_validator("contact_number")
    @classmethod
    def validate_contact_number(cls, v):
        # 🔥 Add this guard clause to handle None or empty optional fields
        if not v or not isinstance(v, str) or not v.strip():
            return None
            
        v = v.strip()
        # Ensure it contains at least 7 digits and no obvious dummy numbers like 1234567
        digits_only = re.sub(r"\D", "", v)
        if len(digits_only) < 7:
            raise ValueError("Contact number must contain at least 7 digits.")
        if digits_only in ["1234567", "0000000", "1111111", "123456789"]:
            raise ValueError("Please provide a valid contact number.")
        return v

class LeadCaptureResponse(BaseModel):
    status: str = Field(default="success")
    message: str = Field(default="Lead captured successfully")
    lead_id: str