import os
from openai import OpenAI
from dotenv import load_dotenv

# Automatically load key-value pairs from .env into os.environ
load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    default_headers={
        "HTTP-Referer": "https://github.com/your-repo",
        "X-OpenRouter-Title": "RAG Pipeline"
    }
)

def generate_embedding(text: str, model: str = "openai/text-embedding-3-small") -> list[float]:
    safe_text = text if text and text.strip() else "empty"
    response = client.embeddings.create(
        model=model,
        input=safe_text
    )
    return response.data[0].embedding