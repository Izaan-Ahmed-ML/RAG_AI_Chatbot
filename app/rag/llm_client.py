import os
import time
from google import genai
from google.genai.errors import ServerError
from dotenv import load_dotenv

load_dotenv()

def generate_answer(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is missing.")

    system_instruction = "You are a helpful, professional AI assistant for MoinSystems AI. Answer the user's question accurately using ONLY the provided knowledge chunks."
    client = genai.Client(api_key=api_key)

    max_retries = 3
    delay = 2  # initial delay in seconds

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model="gemini-flash-lite-latest",
                contents=prompt,
                config={
                    "system_instruction": system_instruction,
                    "temperature": 0.2
                }
            )
            return response.text
        except ServerError as e:
            if e.code == 503 and attempt < max_retries - 1:
                print(f"[!] Model experiencing high demand (503). Retrying in {delay} seconds... (Attempt {attempt + 1}/{max_retries})")
                time.sleep(delay)
                delay *= 2  # Exponential backoff
            else:
                raise e