# app/rag/query_preparation.py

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

# app/rag/query_preparation.py

#to determine intent and lead state based on the current query and chat history
import json
from app.rag.llm_client import generate_answer


def determine_session_state(
    query: str, history: list[dict]
) -> tuple[str, str]:
    query_lower = query.lower().strip()

    # --- TIER 1: Fast Rule-Based / Keyword Check (Zero Latency) ---
    if any(
        w in query_lower
        for w in ["price", "cost", "quote", "pricing", "rate", "fee", "rates"]
    ):
        return "pricing_inquiry", "engaged_visitor"

    if any(
        w in query_lower
        for w in [
            "order",
            "buy",
            "purchase",
            "proceed",
            "hire",
            "service",
            "book",
            "start",
        ]
    ):
        return "lead_capture", "engaged_visitor"

    # If conversation history shows deep progression, bump lead state
    if history and len(history) >= 4:
        return "general_inquiry", "engaged_visitor"

    # --- TIER 2: LLM Fallback for Nuanced Intent (Semantic Depth) ---
    history_summary = (
        "\n".join(
            [
                f"{msg.get('role', 'user')}: {msg.get('content', '')}"
                for msg in history[-4:]
            ]
        )
        if history
        else "No prior history"
    )

    prompt = f"""You are an intent and lead qualification classifier for MoinSystems AI.
Analyze the user's latest query and conversation history to classify their intent and lead state.

Allowed Intents:
- "general_inquiry": General questions, greetings, or exploring services.
- "pricing_inquiry": Asking about cost, prices, quotes, rates, or packages.
- "lead_capture": Expressing clear intent to order, buy, hire, book a call, or proceed.

Allowed Lead States:
- "new_visitor": Casual or first-time general questions.
- "engaged_visitor": Asking about pricing, project steps, or deeper details.
- "qualified_lead": Ready to proceed, order, or share contact details.

Conversation History:
{history_summary}

Latest User Query: "{query}"

CRITICAL: Return ONLY a valid JSON object with keys "intent" and "lead_state". Do not include any extra text or markdown formatting outside the JSON.
Example:
{{"intent": "general_inquiry", "lead_state": "new_visitor"}}
"""

    try:
        response = generate_answer(prompt)
        cleaned_response = (
            response.replace("```json", "").replace("```", "").strip()
        )
        data = json.loads(cleaned_response)
        return data.get("intent", "general_inquiry"), data.get(
            "lead_state", "new_visitor"
        )
    except Exception:
        # Ultimate fallback
        return "general_inquiry", "new_visitor"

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

