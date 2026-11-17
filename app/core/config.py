from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
from pydantic import computed_field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    app_env: str = "local"
    app_url: str = "http://127.0.0.1:8000"
    allowed_origins: str = "http://localhost:5173"
    app_secret: str
    rate_limit: str = "30/minute"

    # Database
    database_url: str

    # LLM and embeddings (needed from Day 2 and Day 4)
    llm_provider: str = "openai"
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    embedding_model: str = ""

    # Email (needed on Day 6)
    email_provider: str = "smtp"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    lead_email_to: str = ""
    

    # Automatically splits the allowed_origins string into a list for CORS middleware
    @computed_field
    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

settings = Settings()
