import secrets
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "sqlite:///./gramasethu.db"
    secret_key: str = secrets.token_urlsafe(32)
    access_token_minutes: int = 720
    app_env: str = "development"
    escalation_hours: int = 72
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
