import os
from dotenv import load_dotenv
load_dotenv(override=True)
from app.rag.LLm_providers.provider import (
    BaseLLMProvider,
    GoogleGenAIProvider,
    OpenAIProvider,
    ClaudeProvider,
    OpenRouterProvider
)

from typing import AsyncGenerator


load_dotenv()

def get_llm_provider() -> BaseLLMProvider:
    provider_name = os.getenv("LLM_PROVIDER", "google").lower()
    
    if provider_name in ["google", "gemini"]:
        return GoogleGenAIProvider(model_name=os.getenv("LLM_MODEL", "gemini-flash-lite-latest"))
    elif provider_name == "openai":
        return OpenAIProvider(model_name=os.getenv("LLM_MODEL", "gpt-4o-mini"))
    elif provider_name in ["claude", "anthropic"]:
        return ClaudeProvider(model_name=os.getenv("LLM_MODEL", "claude-3-5-sonnet-latest"))
    elif provider_name == "openrouter":
        return OpenRouterProvider(model_name=os.getenv("LLM_MODEL", "openai/gpt-4o-mini"))
    else:
        raise ValueError(f"Unsupported LLM provider: '{provider_name}'")

def generate_answer(prompt: str) -> str:
    provider = get_llm_provider()
    
    # Print out which provider is handling the request
    print(f"\n[⚡ LLM Provider Used: {type(provider).__name__} | Model: {provider.model_name}]")
    
    return provider.generate(prompt)

async def generate_answer_stream(prompt: str):
    provider = get_llm_provider()
    # Calls the unified generator implementation across any provider chosen
    for chunk in provider.generate_stream(prompt):
        if chunk:
            yield chunk