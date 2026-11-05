import os
import json
from sqlalchemy import create_engine, select, func, text
from sqlalchemy.orm import sessionmaker
from app.db.models.knowledge import KnowledgeDocument, KnowledgeChunk
from app.rag.loader import run_ingestion

def run_tests():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL is not set.")
        
    engine = create_engine(db_url)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    print("=== STARTING RAG INGESTION VERIFICATION SUITE ===\n")

    try:
        # Test 2.7: Verify pgvector extension & vector dimension/column
        print("[*] Testing Task 2.7: Verifying pgvector extension...")
        ext_check = session.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector';")).scalar()
        assert ext_check == 'vector', "pgvector extension is NOT enabled in PostgreSQL!"
        print("[+] SUCCESS: pgvector extension is active.")

        # Test 2.1 & 2.10: Run full dataset ingestion into a clean test cycle
        print("\n[*] Testing Tasks 2.1 & 2.10: Running dataset ingestion...")
        # Run ingestion programmatically
        run_ingestion()
        print("[+] SUCCESS: Ingestion script executed without errors.")

        # Test 2.4 & 2.8: Verify Versioning & Metadata Tracking (KnowledgeDocument)
        print("\n[*] Testing Tasks 2.4 & 2.8: Checking Document Versioning & Source Metadata...")
        docs = session.scalars(select(KnowledgeDocument)).all()
        assert len(docs) > 0, "No KnowledgeDocument found!"
        for doc in docs:
            print(f"    - Document ID: {doc.id} | Source: {doc.source_name} | Version: {doc.version} | Status: {doc.status}")
            assert doc.version is not None, "Dataset version missing in KnowledgeDocument!"

        # Test 2.2, 2.3, 2.5, 2.8 & 2.10: Record counts, chunks, and field completeness
        print("\n[*] Testing Tasks 2.2, 2.3, 2.5, 2.8, 2.10: Verifying Chunk Records & Metadata Completeness...")
        chunk_count = session.scalar(select(func.count(KnowledgeChunk.id)))
        print(f"    - Total Chunks Ingested: {chunk_count}")
        assert chunk_count > 0, "No chunks found in database!"

        # Fetch a sample chunk to verify fields (id, title, category, tags, intents, metadata, embeddings)
        sample = session.scalars(select(KnowledgeChunk)).first()
        print(f"    - Inspecting sample record ID: {sample.record_id}")
        
        assert sample.record_id, "Missing record ID!"
        assert sample.title, "Missing title!"
        assert sample.category, "Missing category!"
        assert isinstance(sample.tags, list), "Tags must be a list array!"
        assert isinstance(sample.intents, list), "Intents must be a list array!"
        assert isinstance(sample.meta, dict), "Metadata must be a dictionary (JSONB)!"
        
        # Verify embedding dimension (Task 2.7 & 2.6)
        vector_dim = len(sample.embedding) if sample.embedding else 0
        print(f"    - Embedding vector dimensions: {vector_dim}")
        assert vector_dim == 1536, f"Expected vector dimension 1536, got {vector_dim}!"
        print("[+] SUCCESS: All schema fields and vector dimensions are valid and complete.")

        # Test 2.9: Verify Idempotency (Re-running ingestion doesn't duplicate records)
        print("\n[*] Testing Task 2.9: Verifying Idempotency (Re-running ingestion)...")
        initial_count = chunk_count
        
        # Re-run ingestion
        run_ingestion()
        
        post_run_count = session.scalar(select(func.count(KnowledgeChunk.id)))
        print(f"    - Chunk count before re-run: {initial_count}")
        print(f"    - Chunk count after re-run: {post_run_count}")
        
        assert initial_count == post_run_count, "Idempotency failed! Re-running ingestion created duplicate records."
        print("[+] SUCCESS: Idempotency verified. Existing records were updated safely without creating duplicates.")

        print("\n=== ALL PIPELINE TESTS PASSED SUCCESSFULLY! ===")

    except AssertionError as e:
        print(f"\n[-] TEST FAILED: {e}")
        raise
    finally:
        session.close()

if __name__ == "__main__":
    run_tests()