import re
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from .missing_state import LeadStateMachine
from pydantic import ValidationError
from app.schemas.leads import LeadCaptureRequest
import re

# Simple deterministic rules for pricing & commercial intents
PRICING_KEYWORDS = ["price", "pricing", "cost", "quote", "rate", "how much", "charge", "package"]

def detect_commercial_intent(user_message: str) -> bool:
    """Detects if user message contains pricing/quote or commercial intent."""
    text_lower = user_message.lower()
    return any(re.search(rf"\b{kw}\b", text_lower) for kwk in PRICING_KEYWORDS for kw in [kwk])

def process_lead_input(session_token: str, raw_extracted_data: dict):
    try:
        # Strict code-level validation using your existing schema
        validated_lead = LeadCaptureRequest(
            session_token=session_token,
            full_name=raw_extracted_data.get("full_name"),
            email=raw_extracted_data.get("email"),
            contact_number=raw_extracted_data.get("contact_number")
        )
        return {"is_valid": True, "lead": validated_lead, "error": None}
    
    except ValidationError as e:
        # Extract specific failure message (e.g., "Invalid email format.")[cite: 12]
        error_msg = e.errors()[0]["msg"]
        return {"is_valid": False, "lead": None, "error": error_msg}

def extract_lead_candidates(text: str) -> dict:
    """Extract potential email or phone patterns out of unstructured user text."""
    # Look for anything resembling an email candidate (even malformed ones like user@domain)
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+|[\w\.-]+@\w+', text)
    phone_match = re.search(r'\+?\d[\d\s-]{7,}\d', text)
    
    return {
        "email": email_match.group(0) if email_match else None,
        "contact_number": phone_match.group(0) if phone_match else None,
        "full_name": None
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
    if extracted_data["email"] or extracted_data["contact_number"]:
        validation = process_lead_input(session_token=session_id, raw_extracted_data=extracted_data)
        
        if not validation["is_valid"]:
            # Intercept and force correction prompt immediately
            return (
                f"It looks like the email or phone number you provided isn't valid ({validation['error']}). "
                f"Please share a valid email address so we can continue!"
            )
        else:
            # Save validated lead fields into state machine / DB here
            await LeadStateMachine.update_lead(session_id, validation["lead"], db)

    # Base answer rule
    final_response = llm_answer

    # If email/phone is still missing in state machine, force missing field prompt
    if missing_fields and (is_pricing or "email" in missing_fields):
        pricing_explanation = "\n\nPlease note that specific pricing depends on project scope, custom features, and timeline." if is_pricing else ""
        lead_prompt = LeadStateMachine.format_missing_field_prompt(missing_fields)
        final_response = f"{llm_answer}{pricing_explanation}\n\n{lead_prompt}"

    return final_response





