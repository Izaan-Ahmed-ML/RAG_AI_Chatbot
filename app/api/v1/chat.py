from fastapi import APIRouter
from fastapi import APIRouter, HTTPException, status
# Import the Pydantic models we built in Phase 1
from app.schemas.chat import ChatRequest, ChatResponse
# Import RAG pipeline functions from your rag directory
from app.rag.llm_client import generate_answer
from app.rag.generator import generate_prompt
from app.rag.query_preparation import contextualize_query,determine_session_state
from app.rag.retriever import MoinSystemsRetriever
from app.rag.llm_client import generate_answer_stream
from fastapi.responses import StreamingResponse
import json

# router = APIRouter()
router = APIRouter(prefix="/chat", tags=["Chat"])
retriever = MoinSystemsRetriever()

@router.post(
    "/messages",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Process a chat message through the RAG pipeline",
)
async def handle_chat_message(payload: ChatRequest):
    try:
        raw_query = payload.message.strip()
        # Convert Pydantic ChatMessage models back to dicts for RAG functions
        history_dicts = [msg.model_dump() for msg in payload.history]

        # 1. Define fallback/default session state & intent explicitly
        intent, lead_state = determine_session_state(raw_query, history_dicts)

        # 2. Standalone Query Contextualization
        search_query = contextualize_query(raw_query, history_dicts)

        # 3. Knowledge Base Retrieval
        retrieved_chunks = retriever.retrieve(search_query, category_filter=payload.category)

        # 4. Prompt Assembly & Fallback Handling
        prompt = generate_prompt(
            user_query=search_query,
            retrieved_chunks=retrieved_chunks,
            chat_history=history_dicts,
            intent=intent,
            lead_state=lead_state,
        )

        # 5. Answer Generation
        answer = generate_answer(prompt)

        return ChatResponse(
            answer=answer, intent=intent, lead_state=lead_state
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while processing the chat message: {str(e)}",
        )

@router.post(
"/messages/stream",
summary="Stream chat responses token-by-token via SSE",)
        
async def handle_chat_message_stream(payload: ChatRequest):
    try:
        raw_query = payload.message.strip()
        history_dicts = [msg.model_dump() for msg in payload.history]

        # 1. Intent & Lead State Detection (Hybrid)
        intent, lead_state = determine_session_state(raw_query, history_dicts)

        # 2. Category Filter Sanitization & Contextual Retrieval
        category_filter = (
            payload.category
            if payload.category
            and payload.category.strip() not in ["string", "null"]
            else None
        )
        search_query = contextualize_query(raw_query, history_dicts)
        retrieved_chunks = retriever.retrieve(
            search_query, category_filter=category_filter
        )

        # 3. Prompt Assembly
        prompt = generate_prompt(
            user_query=raw_query,
            retrieved_chunks=retrieved_chunks,
            chat_history=history_dicts,
            intent=intent,
            lead_state=lead_state,
        )

        # 4. SSE Generator Stream
        async def event_generator():
            # Send initial metadata frame (intent & lead_state)
            meta_data = json.dumps(
                {"event": "metadata", "intent": intent, "lead_state": lead_state}
            )
            yield f"data: {meta_data}\n\n"

            # Stream answer tokens as they arrive
            async for token in generate_answer_stream(prompt):
                if token:
                    chunk_data = json.dumps({"event": "token", "content": token})
                    yield f"data: {chunk_data}\n\n"

            # Final completion signal
            yield f"data: {json.dumps({'event': 'done'})}\n\n"

        return StreamingResponse(
            event_generator(), media_type="text/event-stream"
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Streaming error: {str(e)}",
        )

# Day 4: POST /chat/messages (RAG + LLM grounded response)