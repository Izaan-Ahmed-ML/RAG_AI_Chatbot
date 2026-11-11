from typing import List, Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.db.models.lead import LeadSubmission  # Adjust model import name if needed

REQUIRED_FIELDS = ["full_name", "email", "contact_number"]

class LeadStateMachine:
    """Tracks missing lead fields independently of the LLM."""

    @staticmethod
    async def get_missing_fields(session_id: str, db: AsyncSession) -> List[str]:
        """Returns a list of required fields that have not yet been provided."""
        result = await db.execute(
            select(LeadSubmission).where(LeadSubmission.session_id == session_id)
        )
        lead = result.scalars().first()

        if not lead:
            return REQUIRED_FIELDS.copy()

        missing = []
        for field in REQUIRED_FIELDS:
            val = getattr(lead, field, None)
            if not val:
                missing.append(field)
        return missing

    @staticmethod
    def format_missing_field_prompt(missing_fields: List[str]) -> Optional[str]:
        """Generates a natural lead capture prompt based on remaining missing fields."""
        if not missing_fields:
            return None

        if "full_name" in missing_fields and "email" in missing_fields and "contact_number" in missing_fields:
            return "To help us get you an accurate quote, could you please share your name, email address, and phone number?"
        elif "email" in missing_fields and "contact_number" in missing_fields:
            return "Thanks! Could you also provide your email and contact phone number so our team can follow up?"
        elif "email" in missing_fields:
            return "Could you share your best contact email address?"
        elif "contact_number" in missing_fields:
            return "What is the best phone number to reach you at?"
        elif "full_name" in missing_fields:
            return "May I have your name so we know who we're speaking with?"

        return f"To assist you further, please provide: {', '.join(missing_fields)}."