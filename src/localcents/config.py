from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide configuration. Loaded from env vars or .env file."""

    model_config = SettingsConfigDict(
        env_prefix="LOCALCENTS_",
        env_file=".env",
        extra="ignore",
    )

    ollama_host: str = "http://localhost:11434"
    model_name: str = "gemma4:26b"
    temperature: float = 0.0
    max_retries: int = 3
