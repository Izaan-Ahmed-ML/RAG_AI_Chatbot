import os
import glob
import sys
import pytest
import pandas as pd

# Ensure root directory is in PYTHONPATH so app imports work
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from app.rag.retriever import MoinSystemsRetriever
from app.rag.generator import generate_prompt


def find_excel_dataset():
    """Automatically locates the project Excel file in the workspace."""
    # Search in root and data/ directory for .xlsx files
    search_paths = ["*.xlsx", "data/*.xlsx", "**/data/*.xlsx"]
    for pattern in search_paths:
        files = glob.glob(pattern, recursive=True)
        if files:
            return files[0]
    return None


def test_excel_driven_rag_evaluation():
    """Reads test cases directly from the Excel RAG_Evaluation sheet and evaluates accuracy."""
    excel_path = find_excel_dataset()
    if not excel_path:
        pytest.skip("Evaluation Excel spreadsheet not found in workspace.")

    # Read the RAG_Evaluation sheet
    try:
        df = pd.read_excel(excel_path, sheet_name="RAG_Evaluation")
    except Exception as e:
        pytest.fail(f"Failed to read 'RAG_Evaluation' sheet from {excel_path}: {e}")

    # Initialize retriever
    retriever = MoinSystemsRetriever(top_k=5, threshold=0.50)

    matches = 0
    total_rows = len(df)
    evaluation_results = []

    print("\n" + "=" * 70)
    print(f"RUNNING EXCEL-DRIVEN RAG EVALUATION (Source: {os.path.basename(excel_path)})")
    print("=" * 70)

    for _, row in df.iterrows():
        # Handle column name variations safely (e.g. ID, Query, Expected Record, Expected Intent)
        eval_id = str(row.get("ID", row.iloc[0])).strip()
        query = str(row.get("Query", row.iloc[1])).strip()
        expected_record = str(row.get("Expected Record", row.iloc[2])).strip()
        expected_intent = str(row.get("Expected Intent", row.iloc[3])).strip()

        if pd.isna(query) or not query or query == "nan":
            continue

        # Execute RAG retrieval
        chunks = retriever.retrieve(query)
        retrieved_record_ids = [chunk.get("record_id") for chunk in chunks]

        # Compare expected outcome against retrieved records
        matched = expected_record in retrieved_record_ids

        if matched:
            matches += 1
            status = "MATCH"
        else:
            status = "MISS"

        evaluation_results.append({
            "id": eval_id,
            "query": query,
            "expected_record": expected_record,
            "expected_intent": expected_intent,
            "retrieved_ids": retrieved_record_ids,
            "status": status
        })

        print(f"[{eval_id}] {status} | Query: '{query}'")
        print(f"    -> Expected Record: {expected_record} (Intent: {expected_intent})")
        print(f"    -> Retrieved IDs:   {retrieved_record_ids}\n" + "-" * 50)

    accuracy = (matches / total_rows) * 100 if total_rows > 0 else 0
    print("=" * 70)
    print(f"Evaluation Complete: {matches}/{total_rows} matched expected records ({accuracy:.1f}%)")
    print("=" * 70)

    # Assert benchmark threshold (e.g., >= 75% alignment with expected spreadsheet outcomes)
    assert accuracy >= 75.0, f"RAG evaluation accuracy fell to {accuracy}%, failing benchmark requirement."