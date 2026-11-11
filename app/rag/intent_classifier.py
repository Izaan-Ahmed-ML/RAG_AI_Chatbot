
from app.rag.llm_client import generate_answer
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