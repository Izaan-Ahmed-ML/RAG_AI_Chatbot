from app.rag.retriever import MoinSystemsRetriever
from app.rag.generator import generate_prompt
from app.rag.llm_client import generate_answer
from app.rag.query_preparation import contextualize_query

if __name__ == "__main__":
    # 1. Initialize retriever and chat history container
    retriever = MoinSystemsRetriever(top_k=3, threshold=0.3)
    chat_history = []

    print("=== MoinSystems AI Interactive Chat (Type 'exit' or 'quit' to stop) ===")
    
    # Optional category filter set once at start (or inside loop if you prefer)
    category_input = input("Enter optional category filter (leave blank for none): ").strip()
    category_filter = category_input if category_input else None

    while True:
        raw_query = input("\nEnter your query: ").strip()
        if raw_query.lower() in ["exit", "quit"]:
            break
        if not raw_query:
            continue

        # 1. Task 3.2: Rewrite follow-up query into standalone vector search query
        search_query = contextualize_query(raw_query, chat_history)
        print(f"\n[1] Raw Input: '{raw_query}'")
        if search_query != raw_query:
            print(f"    Rewritten Vector Search Query: '{search_query}'")

        # 2. Retrieve chunks using the standalone search query
        chunks = retriever.retrieve(search_query, category_filter=category_filter)
        print(f"[2] Retriever found {len(chunks)} relevant chunks.")

        # 3. Generate final prompt passing the original raw query and chat history
        prompt = generate_prompt(raw_query, chunks, chat_history=chat_history)
        answer = generate_answer(prompt)

        print("\n=== MoinSystems AI Answer ===")
        print(answer)

        # 4. Append turn to history
        chat_history.append({"role": "user", "content": raw_query})
        chat_history.append({"role": "assistant", "content": answer})

        # Add a quick helper function to contextualize follow-up queries for the retriever
def prepare_query(current_query: str, chat_history: list[dict]) -> str:
    """
    Task 3.2: If the query is vague/dependent on history (like 'what type'),
    combine it with the last user turn so the retriever gets a proper search term.
    """
    if not chat_history:
        return current_query
        
    # Simple heuristic or quick check for short/dependent follow-ups
    if len(current_query.split()) < 6 and any(word in current_query.lower() for word in ["what type", "example", "how much", "that", "it", "they"]):
        last_user_message = next((msg["content"] for msg in reversed(chat_history) if msg["role"] == "user"), "")
        if last_user_message:
            # Combine them for better vector search: e.g., "you deal with apis?" + "what type give 3 example"
            return f"{last_user_message} - {current_query}"
            
    return current_query