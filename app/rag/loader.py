import os
import json
import argparse
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ValidationError
from dotenv import load_dotenv
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import insert
from dotenv import load_dotenv
# Absolute imports based on your root 'app' package
from app.db.base import Base
from app.db.models.knowledge import KnowledgeDocument, KnowledgeChunk
# Import the embedding function from your new module
from app.rag.embeddings import generate_embedding

@dataclass
class Settings:
    database_url: str
    dataset_path: str
    embedding_model: str
    dataset_version: str
    source_name: str

class KnowledgeRecord(BaseModel):
    id: str
    title: str
    category: str
    tags: List[str] = Field(default_factory=list)
    intents: List[str] = Field(default_factory=list)
    content: str
    embedding_text: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

def load_settings() -> Settings:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL environment variable is required.")
        
    return Settings(
        database_url=db_url,
        dataset_path=os.getenv("DATASET_PATH", "data\RAG_Knowledge.json"),
        embedding_model=os.getenv("EMBEDDING_MODEL","gemini-embedding-001"),
        dataset_version=os.getenv("DATASET_VERSION", "1.0.0"),
        source_name=os.getenv("DATASET_SOURCE_NAME", "chatbot_rag_dataset")
    )

def run_ingestion(input_file_path: Optional[str] = None):
    settings = load_settings()
    file_path = input_file_path or settings.dataset_path

    print(f"[*] Loading dataset from: {file_path}")
    print(f"[*] Using embedding model: {settings.embedding_model}")
    print(f"[*] Dataset version: {settings.dataset_version}")

    engine = create_engine(settings.database_url)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    try:
        # 1. Ensure/Get KnowledgeDocument parent record
        stmt = select(KnowledgeDocument).where(
            KnowledgeDocument.version == settings.dataset_version,
            KnowledgeDocument.source_name == settings.source_name
        )
        doc = session.scalars(stmt).first()
        
        if not doc:
            doc = KnowledgeDocument(
                source_name=settings.source_name,
                version=settings.dataset_version,
                source_uri=file_path,
                status="active"
            )
            session.add(doc)
            session.commit()
            session.refresh(doc)
            print(f"[+] Created new KnowledgeDocument record with ID: {doc.id}")
        else:
            print(f"[*] Using existing KnowledgeDocument record with ID: {doc.id}")

        valid_records = []
        error_count = 0

        # 2. Stream-read and validate JSONL
        with open(file_path, "r", encoding="utf-8") as f:
            for line_number, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    raw_data = json.loads(line)
                    record = KnowledgeRecord(**raw_data)
                    valid_records.append(record)
                except (json.JSONDecodeError, ValidationError) as e:
                    error_count += 1
                    print(f"[-] Validation error on line {line_number}: {e}")

        print(f"[*] Validation passed: {len(valid_records)} records ready for upsert.")

        # 3. Idempotent Upsert into KnowledgeChunk
        for rec in valid_records:
            text_to_embed = rec.embedding_text or rec.content
            vector_embedding = generate_embedding(text_to_embed, settings.embedding_model)

            stmt = insert(KnowledgeChunk).values(
                record_id=rec.id,
                title=rec.title,
                content=rec.content,
                category=rec.category,
                tags=rec.tags,
                intents=rec.intents,
                meta=rec.metadata,
                document_id=doc.id,
                embedding=vector_embedding
            )

            upsert_stmt = stmt.on_conflict_do_update(
                index_elements=['record_id'],
                set_={
                    'title': stmt.excluded.title,
                    'content': stmt.excluded.content,
                    'category': stmt.excluded.category,
                    'tags': stmt.excluded.tags,
                    'intents': stmt.excluded.intents,
                    'metadata': stmt.excluded.metadata,
                    'document_id': stmt.excluded.document_id,
                    'embedding': stmt.excluded.embedding,
                }
            )
            session.execute(upsert_stmt)

        session.commit()
        print(f"[+] Successfully upserted {len(valid_records)} records into database.")

    except Exception as e:
        session.rollback()
        print(f"[-] Ingestion failed: {e}")
        raise
    finally:
        session.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest RAG dataset via loader.")
    parser.add_argument("--input", type=str, help="Path to the JSONL dataset file")
    args = parser.parse_args()
    
    run_ingestion(args.input)