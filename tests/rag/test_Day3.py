import sys
import os

# Ensure parent directory is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from app.rag.retriever import MoinSystemsRetriever
from app.rag.generator import generate_prompt
from app.rag.llm_client import generate_answer

def run_day3_evaluation():
    print("==================================================")
    print("     DAY 3 RAG RETRIEVAL & EVALUATION SUITE       ")
    print("==================================================")
    
    # 1. Initialize retriever with configurable top_k and threshold
    retriever = MoinSystemsRetriever(top_k=3, threshold=0.60)
    
    test_queries = [
        "How can n8n help automate workflows?",
        "What are the company details and pricing?",
        "Quantum computing warp drive metrics" # Low-confidence test for threshold filtering
    ]

    for idx, query in enumerate(test_queries, 1):
        print(f"\n[Test Case {idx}] Query: '{query}'")
            
        # 2. Retrieve chunks using your retrieve() method
        chunks = retriever.retrieve(query)
        print(f"-> Retriever found {len(chunks)} chunks passing threshold:")
        for chunk in chunks:
            print(f"   [ID: {chunk['record_id']}] Score: {chunk['similarity_score']} | Title: {chunk['title']}")
            
        # 3. Generate prompt using your generator module
        prompt = generate_prompt(query, chunks)
        print(f"-> Prompt generated successfully (Length: {len(prompt)} chars).")
        
        # 4. Generate answer via LLM client
        try:
            answer = generate_answer(prompt)
            print(f"-> LLM Answer:\n{answer[:300]}...")
        except Exception as e:
            print(f"-> Generation note: {e}")
            
        print("-" * 50)

    print("\n[+] Day 3 Evaluation Suite executed successfully!")

if __name__ == "__main__":
    run_day3_evaluation()