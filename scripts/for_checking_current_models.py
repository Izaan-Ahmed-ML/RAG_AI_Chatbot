import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# List available models and check their supported generation/embedding methods
for model in client.models.list():
    print(f"Model Name: {model.name}")
    print(f"Supported Actions: {model.supported_actions}")
    print("-" * 40)