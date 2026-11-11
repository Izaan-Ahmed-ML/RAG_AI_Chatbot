# app/rag/query_preparation.py


# app/rag/query_preparation.py

#to determine intent and lead state based on the current query and chat history
import json
from app.rag.llm_client import generate_answer

REWRITE_PROMPT_TEMPLATE = """You are an expert query reformulation assistant.
Given a recent conversation history and a follow-up user query, your job is to rewrite the follow-up query into a clear, standalone search query that contains all necessary context for vector retrieval.

### Rules:
1. Do NOT answer the user query.
2. If the user query is already self-contained and clear, return it unchanged.
3. If the user query relies on context from the history (e.g., pronouns like 'that', 'it', 'types of those'), replace them with explicit details from the previous messages.
4. Output ONLY the rewritten standalone query string. Do not add quotes, explanations, or prefixes.

### Conversation History:
{chat_history}

### Follow-up Query:
{current_query}

### Standalone Search Query:
"""



def contextualize_query(current_query: str, chat_history: list[dict], max_history: int = 4) -> str:
    """
    Task 3.2: Contextualizes vague/dependent follow-up queries into a standalone 
    search query optimized for vector similarity search.
    """
    if not chat_history:
        return current_query

    # Format the recent turns for the rewriter
    recent_turns = chat_history[-max_history:]
    formatted_history = ""
    for msg in recent_turns:
        role = "User" if msg.get("role") == "user" else "Assistant"
        formatted_history += f"{role}: {msg.get('content', '').strip()}\n"

    # Build the prompt for query reformulation
    prompt = REWRITE_PROMPT_TEMPLATE.format(
        chat_history=formatted_history,
        current_query=current_query
    )

    try:
        # Fast LLM call to get the standalone query
        rewritten_query = generate_answer(prompt).strip()
        # Clean up any residual quotes if returned by the LLM
        return rewritten_query.replace('"', '').replace("'", "")
    except Exception:
        # Safe fallback: if the LLM call fails, default to original query
        return current_query

