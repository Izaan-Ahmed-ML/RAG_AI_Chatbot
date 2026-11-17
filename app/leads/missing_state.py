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

        # Clean, natural dynamic prompt for whatever is missing
        if len(missing_fields) == 1:
            field_name = missing_fields[0].replace("_", " ")
            return f"Could you please share your {field_name} so we can finalize your request?"
        
        formatted_fields = ", ".join([f.replace("_", " ") for f in missing_fields])
        return f"To assist you further, please provide your {formatted_fields}."

    @staticmethod
    async def update_lead(session_id: str, lead_data, db: AsyncSession):
        """Upserts or updates lead submission details, preserving existing values."""
        
        def get_val(data, key):
            if isinstance(data, dict):
                return data.get(key)
            return getattr(data, key, None)
        
        print(f"🐞 [DEBUG] Updating Lead for Session ID: {session_id} with Data: {lead_data}")
        # 1. Check if a lead submission already exists for this session
        result = await db.execute(
            select(LeadSubmission).where(LeadSubmission.session_id == session_id)
        )
        print(f"🐞 [DEBUG] Debug result from update lead: {result}")
        lead = result.scalars().first()

        # Extract incoming values
        fn = get_val(lead_data, "full_name")
        em = get_val(lead_data, "email")
        cn = get_val(lead_data, "contact_number")

        if not lead:
            # Provide empty string fallbacks for NOT NULL database columns
            lead = LeadSubmission(
                session_id=session_id,
                full_name=fn or "",
                email=em or "",
                contact_number=cn or ""
            )
            print(f"🐞 [DEBUG] new lead output: {lead}")
            db.add(lead)
        else:
            # Only update fields if new non-null values were provided
            if fn:
                lead.full_name = fn
            if em:
                lead.email = em
            if cn:
                lead.contact_number = cn
        print("🐞 [DEBUG] Committing lead update to the database.")
        await db.commit()
        await db.refresh(lead)
        return lead