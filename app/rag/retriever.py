import os
import psycopg
from dotenv import load_dotenv
from typing import Optional, List, Dict, Any

load_dotenv()

from app.rag.embeddings import generate_embedding

class MoinSystemsRetriever:
    def __init__(self, top_k: int = 3, threshold: float = 0.60):
        self.top_k = top_k
        self.threshold = threshold
        
        db_url = os.getenv("DATABASE_URL", "")
        if "+psycopg" in db_url:
            db_url = db_url.replace("postgresql+psycopg://", "postgresql://")
            db_url = db_url.replace("postgresql+psycopg2://", "postgresql://")
        self.db_url = db_url

        if not self.db_url:
            raise ValueError("DATABASE_URL environment variable is missing or invalid.")

    

    def retrieve(self, query_text: str, category_filter: Optional[str] = None):
        # 1. Generate query embedding
        query_vector = generate_embedding(query_text)
        vector_str = str(query_vector)

        # 2. Connect to database and execute vector search query
        with psycopg.connect(self.db_url) as conn:
            with conn.cursor() as cur:
                sql = """
                    SELECT 
                        record_id, 
                        title, 
                        category,
                        content, 
                        1 - (embedding <=> %s::vector) AS similarity_score
                    FROM knowledge_chunk
                """
                params = [vector_str]

                # Dynamically apply category filter if provided
                if category_filter:
                    sql += " WHERE category = %s"
                    params.append(category_filter)

                sql += """
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s;
                """
                # Extend params to include the second vector_str and top_k
                params.extend([vector_str, self.top_k])

                # Pass the dynamic params list instead of a hardcoded tuple
                cur.execute(sql, params)
                rows = cur.fetchall()

        # 3. Process and apply relevance threshold filtering
        filtered_chunks = []
        for record_id, title, category, content, similarity_score in rows:
            if similarity_score >= self.threshold:
                filtered_chunks.append({
                    "record_id": record_id,
                    "title": title,
                    "category": category,
                    "content": content,
                    "similarity_score": float(similarity_score)
                })

        return filtered_chunks