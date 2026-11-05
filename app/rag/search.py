import os
from dotenv import load_dotenv
import psycopg

# Load environment variables from .env
load_dotenv()

from app.rag.embeddings import generate_embedding

def search_similar_chunks(query_text: str, top_k: int = 3):
    # 1. Generate embedding for user query
    query_vector = generate_embedding(query_text)
    
    # Convert vector list to string format for pgvector casting: '[0.022, -0.005, ...]'
    vector_str = str(query_vector)

    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL environment variable is missing.")
    # Clean connection string for raw psycopg
    if "+psycopg" in db_url:
        db_url = db_url.replace("postgresql+psycopg://", "postgresql://")
        db_url = db_url.replace("postgresql+psycopg2://", "postgresql://")

    # 2. Connect using psycopg (Version 3)
    with psycopg.connect(db_url) as conn:
        with conn.cursor() as cur:
            sql = """
                SELECT 
                    record_id, 
                    title, 
                    1 - (embedding <=> %s::vector) AS similarity_score
                FROM knowledge_chunk
                ORDER BY embedding <=> %s::vector
                LIMIT %s;
            """
            cur.execute(sql, (vector_str, vector_str, top_k))
            results = cur.fetchall()

            print(f"\n--- TOP MATCHES FOR: '{query_text}' ---")
            for record_id, title, score in results:
                print(f"ID: {record_id} | Title: {title} | Similarity: {score:.4f}")

if __name__ == "__main__":
    search_similar_chunks("How can n8n help automate workflows?")