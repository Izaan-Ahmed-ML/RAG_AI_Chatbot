import secrets
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.db.models.chat import ChatSession
from app.schemas.chat import ChatSessionCreate, ChatSessionResponse

router = APIRouter(prefix="/sessions", tags=["Sessions"])

@router.post("/", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_chat_session(
    payload: ChatSessionCreate = ChatSessionCreate(),
    db: AsyncSession = Depends(get_db)
):
    print("🔥 BACKEND HIT: POST /api/v1/sessions/ received a request!")
    
    """
    Creates and initializes a new chat session with a server-controlled session token.
    """
    session_token = secrets.token_hex(32)  # Generates a secure 64-character token
    
    db_session = ChatSession(
        session_token=session_token,
        source_page=payload.source_page,
        status="active"
    )
    
    db.add(db_session)
    await db.commit()
    await db.refresh(db_session)
    
    return db_session