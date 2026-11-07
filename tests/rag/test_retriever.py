from app.rag.retriever import MoinSystemsRetriever

if __name__ == "__main__":
    retriever = MoinSystemsRetriever(top_k=3, threshold=0.65)
    results = retriever.retrieve("How can n8n help automate workflows?")
    
    print(f"\nRetrieved {len(results)} relevant chunks:")
    for chunk in results:
        print(f"- [{chunk['similarity_score']:.4f}] {chunk['title']} ({chunk['record_id']})")