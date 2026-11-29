import secrets
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "sqlite:///./gramasethu.db"
    secret_key: str = secrets.token_urlsafe(32)
    access_token_minutes: int = 720
    escalation_hours: int = 72
    upload_dir: str = "uploads"
    max_upload_bytes: int = 10_000_000
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
