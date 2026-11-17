from fastapi import APIRouter
from fastapi import APIRouter, HTTPException, status
# Import the Pydantic models we built in Phase 1
from app.schemas.chat import ChatRequest, ChatResponse
# Import RAG pipeline functions from your rag directory
from app.rag.llm_client import generate_answer
from app.rag.generator import generate_prompt
from app.rag.query_preparation import contextualize_query
from app.rag.intent_classifier import determine_session_state
from app.rag.retriever import MoinSystemsRetriever
from app.rag.llm_client import generate_answer_stream
from fastapi.responses import StreamingResponse
import json
from app.db.session import get_db
from app.db.models.chat import ChatMessage as ChatMessageModel, ChatSession
from sqlalchemy.future import select
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.leads.missing_state import LeadStateMachine
from app.leads.manager import extract_lead_candidates, process_lead_input
from app.email.email_adapter import send_lead_notification_email
from fastapi import APIRouter, Depends, HTTPException, Request, status
from app.core.limiter import limiter

# router = APIRouter()
router = APIRouter(prefix="/chat", tags=["Chat"])
retriever = MoinSystemsRetriever()

@router.post(
    "/messages",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Process a chat message through the RAG pipeline"
)
@limiter.limit("3/minute")
async def handle_chat_message(
    request: Request,  # <--- Add this argument here
    payload: ChatRequest,
    db: AsyncSession = Depends(get_db)
):
    try:
        raw_query = payload.message.strip()

        # 1. Handle Session & Persistence Lookup if token is provided
        session_id = None
        history_dicts = []
        
        if payload.session_token:
            result = await db.execute(
                select(ChatSession).where(ChatSession.session_token == payload.session_token)
            )
            chat_session = result.scalars().first()
            
            if not chat_session:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Session token '{payload.session_token}' not found. Please create a valid session first."
                )
            
            # ✅ CORRECT: Assign session_id properly from the database object
            session_id = chat_session.id
            
            # Save current user message
            user_msg = ChatMessageModel(
                session_id=session_id,
                sender="user",
                content=raw_query,
                intent=None
            )
            db.add(user_msg)
            await db.commit()

            # ✅ Lead extraction & email notification logic now runs safely with a valid session_id
            extracted_data = extract_lead_candidates(raw_query)

            print(f"🐞 [DEBUG] Extracted Data Keys: {extracted_data}")
            if extracted_data.get("email") or extracted_data.get("contact_number") or extracted_data.get("full_name"):
                validation = process_lead_input(session_token=str(session_id), raw_extracted_data=extracted_data)
                print(f"🐞 [DEBUG] Validation Result: {validation}")
                if validation["is_valid"] and validation.get("lead"):
                    # 1. Update/Save lead fields into PostgreSQL via state machine

                    await LeadStateMachine.update_lead(str(session_id), validation["lead"], db)
                    print(f"🐞 [DEBUG] Updated Lead: {validation['lead']}")
                    
                    # 2. Trigger email notification immediately once valid contact info is received
                    lead_dict = validation["lead"].dict() if hasattr(validation["lead"], "dict") else dict(validation["lead"])
                    send_lead_notification_email(lead_dict)

            # Fetch history from DB
            history_query = await db.execute(
                select(ChatMessageModel)
                .where(ChatMessageModel.session_id == session_id)
                .order_by(ChatMessageModel.created_at.asc())
            )
            db_messages = history_query.scalars().all()

            history_dicts = [
                {"sender": msg.sender, "content": msg.content} 
                for msg in db_messages[:-1] 
            ]
        else:
            history_dicts = [msg.model_dump() for msg in payload.history]

        # # 2. Define fallback/default session state & intent explicitly
        intent, lead_state = determine_session_state(raw_query, history_dicts)

        # Fetch missing fields from the database state machine
        missing_fields = await LeadStateMachine.get_missing_fields(str(session_id), db)
        print(f"🐞 [DEBUG] Session ID: {session_id}")
        print(f"🐞 [DEBUG] Missing Fields: {missing_fields}")
        print(f"🐞 [DEBUG] Current Lead State: {lead_state}")
        # # 3. Standalone Query Contextualization
        search_query = contextualize_query(raw_query, history_dicts)
        
        # # 4. Knowledge Base Retrieval
        retrieved_chunks = retriever.retrieve(search_query, category_filter=payload.category)
            

        # # 5. Prompt Assembly & Fallback Handling
        prompt = generate_prompt(
            user_query=search_query,
            retrieved_chunks=retrieved_chunks,
            chat_history=history_dicts,
            intent=intent,
            lead_state=lead_state,
        )

        # # 6. Answer Generation (Task 5.5: Answer-First Base Content)
        answer = generate_answer(prompt)

        # # 6.5. Lead State Machine & Prompt Append (Tasks 5.4, 5.5, 5.6)
        if session_id and (intent in ["pricing_inquiry", "lead_capture"] or lead_state in ["engaged_visitor", "qualified_lead"]):
            missing_fields = await LeadStateMachine.get_missing_fields(str(session_id), db)
            
            if missing_fields:
                pricing_note = "\n\nPlease note that specific pricing depends on project scope, custom features, and timeline." if intent == "pricing_inquiry" else ""
                lead_prompt = LeadStateMachine.format_missing_field_prompt(missing_fields)
                
                # Append pricing note & missing field question after the base answer
                answer = f"{answer}{pricing_note}\n\n{lead_prompt}"

        # # 7. Save Assistant Message if session is active
        if session_id:
            assistant_msg = ChatMessageModel(
                session_id=session_id,
                sender="assistant",
                content=answer,
                intent=intent
            )
            db.add(assistant_msg)
            await db.commit()

        return ChatResponse(
            answer=answer, intent=intent, lead_state=lead_state
        )

    except HTTPException:
        await db.rollback()
        raise

    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred: {str(e)}",
        )
        
@router.post(
    "/messages/stream",
    summary="Stream chat responses token-by-token via SSE",
)
@limiter.limit("3/minute")
async def handle_chat_message_stream(
    request: Request,  # <--- Add this argument here too
    payload: ChatRequest,
    db: AsyncSession = Depends(get_db)
):
    try:
        raw_query = payload.message.strip()

        # 1. Handle Session & Persistence Lookup (Just like the regular endpoint)
        session_id = None
        history_dicts = []
        
        if payload.session_token:
            result = await db.execute(
                select(ChatSession).where(ChatSession.session_token == payload.session_token)
            )
            chat_session = result.scalars().first()
            
            if not chat_session:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Session token '{payload.session_token}' not found. Please create a valid session first."
                )
            
            # ✅ CORRECT: Assign session_id properly from the database object
            session_id = chat_session.id
            
            # Save current user message
            user_msg = ChatMessageModel(
                session_id=session_id,
                sender="user",
                content=raw_query,
                intent=None
            )
            print(f"🐞 [DEBUG] Saving User Message: {raw_query} for Session ID: {session_id}")
            db.add(user_msg)
            await db.commit()

            # ✅ Lead extraction & email notification logic now runs safely with a valid session_id
            extracted_data = extract_lead_candidates(raw_query)
            print(f"🐞 [DEBUG] Extracted Data Keys: {extracted_data}")
            # Check if user typed an email-like string that the regex rejected
            
            invalid_email_detected = None
            if "@" in raw_query and not extracted_data["email"]:
                # Grab the token containing '@' to reference it
                words = raw_query.split()
                for word in words:
                    if "@" in word:
                        invalid_email_detected = word.strip(".,!?")
                        break
                        
                # 🔥 ADD THIS LINE: Pass the invalid email into extracted_data so Pydantic catches it!
                if invalid_email_detected:
                    extracted_data["email"] = invalid_email_detected

            # Capture any validation error messages returned by your rules/Pydantic models
            validation_error_message = None
            
            try:
                if any(extracted_data.values()):
                    # 1. Save partial fields and capture the returned LeadSubmission ORM object
                    lead_record = await LeadStateMachine.update_lead(session_id, extracted_data, db)
                    
                    print(f"🐞 [DEBUG] Lead Record After Update: {lead_record}")
                    
                    # 2. Validate against the merged database record
                    if lead_record:
                        combined_data = {
                            "full_name": lead_record.full_name,
                            "email": lead_record.email,
                            "contact_number": lead_record.contact_number
                        }
                        
                        validation = process_lead_input(session_token=str(session_id), raw_extracted_data=combined_data)
                        print(f"🐞 [DEBUG] Lead Validation Result: {validation}")
                        
                        if not validation.get("is_valid"):
                            validation_error_message = validation.get("error") or validation.get("message")
                            
                        if validation["is_valid"] and validation.get("lead"):
                            lead_obj = validation["lead"]
                            
                            # 🔥 Only send the notification email when the lead is 100% complete
                            if lead_obj.full_name and lead_obj.email and lead_obj.contact_number:
                                lead_dict = lead_obj.model_dump() if hasattr(lead_obj, "model_dump") else dict(lead_obj)
                                send_lead_notification_email(lead_dict)
                                print("✅ Complete lead captured and notification email sent!")
                            else:
                                print("⏳ Lead is partial (missing required fields). Skipping notification email.")

            except Exception as e:
                import traceback
                print(f"🔥 FULL TRACEBACK ERROR: {traceback.format_exc()}")
                await db.rollback()
                raise e


            print(f"🐞 [DEBUG] Invalid Email Detected: {invalid_email_detected}")
            # Fetch history from DB     
            history_query = await db.execute(
                select(ChatMessageModel)
                .where(ChatMessageModel.session_id == session_id)
                .order_by(ChatMessageModel.created_at.asc())
            )
            db_messages = history_query.scalars().all()

            history_dicts = [
                {"sender": msg.sender, "content": msg.content} 
                for msg in db_messages[:-1] 
            ]
        else:
            history_dicts = [msg.model_dump() for msg in payload.history]

        # 2. Intent & Lead State Detection
        intent, lead_state = determine_session_state(raw_query, history_dicts)

        # 3. Category Filter & Contextual Retrieval
        category_filter = (
            payload.category
            if payload.category and payload.category.strip() not in ["string", "null"]
            else None
        )
        # Fetch missing fields from the database state machine
        missing_fields = await LeadStateMachine.get_missing_fields(str(session_id), db)

        # Append the warning to the search query so the LLM sees it
        search_query = contextualize_query(raw_query, history_dicts)

    # 👇 ADD THESE DEBUG PRINTS HERE:
        print(f"DEBUG [Step 1] -> raw_query: {raw_query}")
        print(f"DEBUG [Step 1] -> search_query (contextualized): {search_query}")
        print(f"DEBUG [Step 1] -> intent: {intent}, lead_state: {lead_state}")
        print(f"DEBUG [Step 1] -> missing_fields: {missing_fields}")

        retrieved_chunks = retriever.retrieve(
            search_query, category_filter=category_filter
        )

        # 4. Prompt Assembly
        # # 4. Prompt Assembly
        prompt = generate_prompt(
            user_query=search_query,
            retrieved_chunks=retrieved_chunks,
            chat_history=history_dicts,
            intent=intent,
            lead_state=lead_state,
            email_error=validation_error_message  # <--- Pass the validation error here!
        )

        # 5. SSE Generator Stream with full state alignment
        async def event_generator():
            full_accumulated_answer = ""
            
            # Send initial metadata frame (intent & lead_state)
            meta_data = json.dumps(
                {"event": "metadata", "intent": intent, "lead_state": lead_state}
            )
            yield f"data: {meta_data}\n\n"

            # Stream answer tokens as they arrive
            async for token in generate_answer_stream(prompt):
                if token:
                    full_accumulated_answer += token
                    chunk_data = json.dumps({"event": "token", "content": token})
                    yield f"data: {chunk_data}\n\n"

            # Check for missing lead fields / pricing notes after full accumulation
            if session_id and (intent in ["pricing_inquiry", "lead_capture"] or lead_state in ["engaged_visitor", "qualified_lead"]):
                missing_fields = await LeadStateMachine.get_missing_fields(str(session_id), db)
                
                if missing_fields:
                    pricing_note = "\n\nPlease note that specific pricing depends on project scope, custom features, and timeline." if intent == "pricing_inquiry" else ""
                    lead_prompt = LeadStateMachine.format_missing_field_prompt(missing_fields)
                    
                    appended_suffix = f"{pricing_note}\n\n{lead_prompt}"
                    full_accumulated_answer += appended_suffix
                    
                    # Stream the appended lead questions as a token chunk so the UI gets it live
                    chunk_data = json.dumps({"event": "token", "content": appended_suffix})
                    yield f"data: {chunk_data}\n\n"

            # 6. Save Assistant Message to Database upon completion
            if session_id:
                async with db.begin_nested(): # or direct session commit
                    assistant_msg = ChatMessageModel(
                        session_id=session_id,
                        sender="assistant",
                        content=full_accumulated_answer,
                        intent=intent
                    )
                    db.add(assistant_msg)
                await db.commit()

            # Final completion signal
            yield f"data: {json.dumps({'event': 'done'})}\n\n"

        return StreamingResponse(
            event_generator(), media_type="text/event-stream"
        )

    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Streaming error: {str(e)}",
        )

# Day 4: POST /chat/messages (RAG + LLM grounded response)