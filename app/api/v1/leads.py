import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.db.session import get_db
from app.db.models.chat import ChatSession
from app.db.models.lead import LeadSubmission
from app.schemas.leads import LeadCaptureRequest, LeadCaptureResponse
from app.core.limiter import limiter  # 1. Import your limiter

router = APIRouter(prefix="/lead-capture", tags=["Lead Capture"])

@router.post(
    "",
    response_model=LeadCaptureResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Capture visitor details and register lead"
)
@limiter.limit("5/minute")  # 2. Add rate limit rule (e.g., 5 requests per minute per IP)
async def capture_lead(
    request: Request,        # 3. Add 'request: Request' so the limiter can read the client IP
    payload: LeadCaptureRequest,
    db: AsyncSession = Depends(get_db)
):
    try:
        # 1. Lookup active session
        result = await db.execute(
            select(ChatSession).where(ChatSession.session_token == payload.session_token)
        )
        chat_session = result.scalars().first()
        if not chat_session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid or expired session_token"
            )

        # 2. Update session status to qualified
        chat_session.status = "qualified"

        # 3. Save Lead record
        new_lead = LeadSubmission(
            session_id=chat_session.id,
            full_name=payload.full_name,
            email=payload.email,
            contact_number=payload.contact_number,
            company_name=payload.company_name,
            service_interest=payload.service_interest,
            budget_range=payload.budget_range,
            timeline=payload.timeline,
            project_summary=payload.project_summary
        )
        db.add(new_lead)
        await db.commit()
        await db.refresh(new_lead)

        return LeadCaptureResponse(
            status="success",
            message="Lead capture complete.",
            lead_id=str(new_lead.id)
        )

    except HTTPException:
        await db.rollback()
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to record lead: {str(e)}"
        )