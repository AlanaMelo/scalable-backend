from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "sqlite:///./shortener.db"
    base_url: str = "http://localhost:8000"
    cache_ttl_seconds: int = 300
    rate_limit_per_minute: int = 20


settings = Settings()
