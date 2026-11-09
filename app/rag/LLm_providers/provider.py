import os
import time
import requests
from abc import ABC, abstractmethod
from typing import Generator, Any
from google import genai
from google.genai.errors import ServerError
from openai import OpenAI
from anthropic import Anthropic

# ==========================================
# 1. Abstract Base Class Contract
# ==========================================
class BaseLLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        pass

    @abstractmethod
    def generate_stream(self, prompt: str, **kwargs) -> Generator[str, None, None]:
        pass


# ==========================================
# 2. Google GenAI (Gemini) Provider
# ==========================================
class GoogleGenAIProvider(BaseLLMProvider):
    def __init__(self, model_name: str = "gemini-flash-lite-latest"):
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable is missing.")
        
        self.client = genai.Client(api_key=self.api_key)
        self.model_name = model_name
        self.system_instruction = "You are a helpful, professional AI assistant for MoinSystems AI. Answer the user's question accurately using ONLY the provided knowledge chunks."

    def generate(self, prompt: str, **kwargs) -> str:
        max_retries = 3
        delay = 2  # initial delay in seconds

        for attempt in range(max_retries):
            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config={
                        "system_instruction": self.system_instruction,
                        "temperature": kwargs.get("temperature", 0.2)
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

    def generate_stream(self, prompt: str, **kwargs) -> Generator[str, None, None]:
        response = self.client.models.generate_content_stream(
            model=self.model_name,
            contents=prompt,
            config={
                "system_instruction": self.system_instruction,
                "temperature": kwargs.get("temperature", 0.2)
            }
        )
        for chunk in response:
            if chunk.text:
                yield chunk.text


# ==========================================
# 3. OpenAI Provider
# ==========================================
class OpenAIProvider(BaseLLMProvider):
    def __init__(self, model_name: str = "gpt-4o-mini"):
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable is missing.")
            
        self.client = OpenAI(api_key=self.api_key)
        self.model_name = model_name
        self.system_instruction = "You are a helpful, professional AI assistant for MoinSystems AI. Answer the user's question accurately using ONLY the provided knowledge chunks."

    def generate(self, prompt: str, **kwargs) -> str:
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": self.system_instruction},
                {"role": "user", "content": prompt}
            ],
            temperature=kwargs.get("temperature", 0.2)
        )
        return response.choices[0].message.content

    def generate_stream(self, prompt: str, **kwargs) -> Generator[str, None, None]:
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": self.system_instruction},
                {"role": "user", "content": prompt}
            ],
            temperature=kwargs.get("temperature", 0.2),
            stream=True
        )
        for chunk in response:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content


# ==========================================
# 4. Anthropic Claude Provider
# ==========================================
class ClaudeProvider(BaseLLMProvider):
    def __init__(self, model_name: str = "claude-3-5-sonnet-latest"):
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is missing.")
            
        self.client = Anthropic(api_key=self.api_key)
        self.model_name = model_name
        self.system_instruction = "You are a helpful, professional AI assistant for MoinSystems AI. Answer the user's question accurately using ONLY the provided knowledge chunks."

    def generate(self, prompt: str, **kwargs) -> str:
        response = self.client.messages.create(
            model=self.model_name,
            max_tokens=kwargs.get("max_tokens", 1024),
            system=self.system_instruction,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=kwargs.get("temperature", 0.2)
        )
        return response.content[0].text

    def generate_stream(self, prompt: str, **kwargs) -> Generator[str, None, None]:
        with self.client.messages.stream(
            model=self.model_name,
            max_tokens=kwargs.get("max_tokens", 1024),
            system=self.system_instruction,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=kwargs.get("temperature", 0.2)
        ) as stream:
            for text in stream.text_stream:
                if text:
                    yield text


# ==========================================
# 5. OpenRouter Provider
# ==========================================
class OpenRouterProvider(BaseLLMProvider):
    def __init__(self, model_name: str = "openai/gpt-4o-mini"):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY environment variable is missing.")
            
        self.model_name = model_name
        self.url = "https://openrouter.ai/api/v1/chat/completions"
        self.system_instruction = "You are a helpful, professional AI assistant for MoinSystems AI. Answer the user's question accurately using ONLY the provided knowledge chunks."

    def generate(self, prompt: str, **kwargs) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": self.system_instruction},
                {"role": "user", "content": prompt}
            ],
            "temperature": kwargs.get("temperature", 0.2)
        }
        
        response = requests.post(self.url, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    def generate_stream(self, prompt: str, **kwargs) -> Generator[str, None, None]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": self.system_instruction},
                {"role": "user", "content": prompt}
            ],
            "temperature": kwargs.get("temperature", 0.2),
            "stream": True
        }
        
        with requests.post(self.url, json=payload, headers=headers, stream=True) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if line:
                    line_text = line.decode('utf-8')
                    if line_text.startswith("data: "):
                        data_str = line_text[6:].strip()
                        if data_str == "[DONE]":
                            break
                        try:
                            import json
                            data_json = json.loads(data_str)
                            delta = data_json["choices"][0].get("delta", {})
                            content = delta.get("content")
                            if content:
                                yield content
                        except Exception:
                            pass