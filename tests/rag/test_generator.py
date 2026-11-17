test_rag_evaluation.py# scripts/test_generator.py

from app.rag.retriever import MoinSystemsRetriever
from app.rag.generator import generate_prompt

if __name__ == "__main__":
    # 1. Initialize your retriever service
    retriever = MoinSystemsRetriever(top_k=3, threshold=0.65)
    
    # 2. Define a test user query
    query = "How can n8n help automate workflows?"
    print(f"\n--- Running Test for Query: '{query}' ---")
    
    # 3. Step A: Fetch relevant chunks from PostgreSQL / pgvector
    retrieved_chunks = retriever.retrieve(query)
    print(f"[Tracing] Retrieved {len(retrieved_chunks)} valid chunks passing threshold.")
    
    # 4. Step B: Pass query and chunks into your generator function
    final_prompt = generate_prompt(query, retrieved_chunks)
    
    # 5. Output the result to inspect the structure
    print("\n=== FINAL GENERATED PROMPT ===")
    print(final_prompt)