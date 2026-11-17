import re
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from .missing_state import LeadStateMachine
from pydantic import ValidationError
from app.schemas.leads import LeadCaptureRequest
import re
from app.email.email_adapter import send_lead_notification_email
from pydantic import ValidationError

# Simple deterministic rules for pricing & commercial intents
PRICING_KEYWORDS = ["price", "pricing", "cost", "quote", "rate", "how much", "charge", "package"]

def detect_commercial_intent(user_message: str) -> bool:
    """Detects if user message contains pricing/quote or commercial intent."""
    text_lower = user_message.lower()
    return any(re.search(rf"\b{kw}\b", text_lower) for kwk in PRICING_KEYWORDS for kw in [kwk])



def process_lead_input(session_token: str, raw_extracted_data: dict):
    try:
        # Convert empty strings to None so optional fields don't fail length validation
        cleaned_data = {
            k: (v if v and v.strip() else None) for k, v in raw_extracted_data.items()
        }
        print("checkpoint:1")
        validated_lead = LeadCaptureRequest(
            session_token=session_token,
            full_name=cleaned_data.get("full_name"),
            email=cleaned_data.get("email"),
            contact_number=cleaned_data.get("contact_number")
        )
        print(f"🐞 [DEBUG] Validated Lead Data: {validated_lead}")
        return {"is_valid": True, "lead": validated_lead, "error": None}
        
    except ValidationError as e:
        # Catch Pydantic validation errors (like invalid email format) gracefully
        error_msg = e.errors()[0]["msg"] if e.errors() else "Invalid format."
        return {"is_valid": False, "lead": None, "error": error_msg}

def extract_lead_candidates(text: str) -> dict:
    """Extract potential name, email, or phone patterns out of unstructured user text."""
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+|[\w\.-]+@\w+', text)
    phone_match = re.search(r'\+?\d[\d\s-]{7,}\d', text)
    
    # Simple heuristic to grab a name if "my name is" or "I am" is used
    name_match = re.search(r'(?:my name is|i am|this is)\s+([A-Za-z\s]+?)(?:,|\s+my|\s+and|\s+i|\.|$)', text, re.IGNORECASE)
    
    full_name = name_match.group(1).strip() if name_match else None

    return {
        "email": email_match.group(0) if email_match else None,
        "contact_number": phone_match.group(0) if phone_match else None,
        "full_name": full_name
    }
    
async def process_chat_lead_context(
    session_id: str,
    user_message: str,
    llm_answer: str,
    db: AsyncSession
) -> str:

    is_pricing = detect_commercial_intent(user_message)
    missing_fields = await LeadStateMachine.get_missing_fields(session_id, db)
    
    # Extract any lead candidate from the text
    extracted_data = extract_lead_candidates(user_message)
    
    # Check if user provided an email/phone candidate that needs validation
    if extracted_data["email"] or extracted_data["contact_number"] or extracted_data["full_name"]:
        # Merge with existing state data if needed, or pass raw extracted data
        validation = process_lead_input(session_token=session_id, raw_extracted_data=extracted_data)

        if not validation["is_valid"]:
            return (
                f"It looks like the email or phone number you provided isn't valid ({validation['error']}). "
                f"Please share a valid email address so we can continue!"
            )
        else:
            # 1. Save validated lead fields into PostgreSQL via state machine
            await LeadStateMachine.update_lead(session_id, validation["lead"], db)

                # Fetch the current lead record from the database
        lead_record = await LeadStateMachine.get_lead(session_id, db)
        
        # Trigger email notification immediately once Name, Email, and Phone are present!
        if lead_record and lead_record.full_name and lead_record.email and lead_record.contact_number:
            lead_dict = validation["lead"].dict() if hasattr(validation["lead"], "dict") else dict(validation["lead"])
            send_lead_notification_email(lead_dict)

    # Base answer rule
    final_response = llm_answer

    # If email/phone is still missing in state machine, force missing field prompt
    if missing_fields and (is_pricing or "email" in missing_fields):
        pricing_explanation = "\n\nPlease note that specific pricing depends on project scope, custom features, and timeline." if is_pricing else ""
        lead_prompt = LeadStateMachine.format_missing_field_prompt(missing_fields)
        final_response = f"{llm_answer}{pricing_explanation}\n\n{lead_prompt}"

    return final_response





