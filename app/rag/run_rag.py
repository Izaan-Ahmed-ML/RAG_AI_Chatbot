from app.rag.retriever import MoinSystemsRetriever
from app.rag.generator import generate_prompt
from app.rag.llm_client import generate_answer

if __name__ == "__main__":
    # 1. Initialize retriever
    retriever = MoinSystemsRetriever(top_k=3, threshold=0.65)
    
    # 2. Input user query
    query = "How can n8n help automate workflows?"
    print(f"\n[1] User Query: '{query}'")
    
    # 3. Retrieve chunks
    chunks = retriever.retrieve(query)
    print(f"[2] Retriever found {len(chunks)} relevant chunks.")
    
    # 4. Generate prompt
    prompt = generate_prompt(query, chunks)
    print(f"[3] Prompt assembled successfully.")
    
    # 5. Send to LLM via OpenRouter
    print(f"[4] Sending prompt to LLM via OpenRouter...\n")
    answer = generate_answer(prompt)
    
    print("=== MoinSystems AI Answer ===")
    print(answer)