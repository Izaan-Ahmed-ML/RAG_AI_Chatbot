import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

def generate_embedding(text: str, model: str = None) -> list[float]:
    """
    Generates a vector embedding using Google's native GenAI SDK.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is missing.")

    client = genai.Client(api_key=api_key)
    safe_text = text if text and text.strip() else "empty"
    
    target_model = model or os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")

    response = client.models.embed_content(
        model=target_model,
        contents=safe_text
    )
    return response.embeddings[0].values