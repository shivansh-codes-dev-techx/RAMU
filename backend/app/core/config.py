from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict
from pydantic import ValidationError
from functools import lru_cache
from pathlib import Path
import os
import logging

from dotenv import dotenv_values

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
PROJECT_ENV_FILE = PROJECT_ROOT / ".env"

class Settings(BaseSettings):
    APP_ENV: str = "development"
    DATABASE_URL: str = "sqlite:///./db.sqlite3"
    AUTO_CREATE_SCHEMA: bool = False

    AI_PROVIDER: str = "openai-compatible"
    AI_API_BASE_URL: str = "http://localhost:20128/v1"
    AI_API_KEY: str = ""
    AI_MODEL_NAME: str = "auto/gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_API_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta"
    AI_TEMPERATURE: float = 0.2
    AI_TOP_P: float = 0.9
    AI_CLASSIFICATION_MAX_TOKENS: int = 120
    AI_RESPONSE_MAX_TOKENS: int = 700
    AI_REQUEST_TIMEOUT_SECONDS: float = 45.0
    CORS_ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Requests per minute per client IP for chat / image POSTs and for session creation. 0 disables.
    RATE_LIMIT_CHAT_PER_MINUTE: int = 0
    RATE_LIMIT_SESSIONS_PER_MINUTE: int = 0

    model_config = SettingsConfigDict(env_file=str(PROJECT_ENV_FILE), extra="ignore")

@lru_cache()
def get_settings():
    try:
        settings = Settings()
        file_values = dotenv_values(PROJECT_ENV_FILE)
        for name in (
            "AI_PROVIDER",
            "AI_API_BASE_URL",
            "AI_MODEL_NAME",
            "AI_API_KEY",
            "GEMINI_API_KEY",
        ):
            if name in os.environ and name in file_values and os.environ[name] != file_values[name]:
                if name == "AI_API_KEY":
                    logger.warning(
                        "Configuration source override",
                        extra={"setting": name, "source": "process_environment", "secret": True},
                    )
                else:
                    logger.warning(
                        "Configuration source override",
                        extra={"setting": name, "source": "process_environment"},
                    )
        return settings
    except ValidationError as exc:
        missing = []
        for error in exc.errors():
            if error.get("type") == "missing":
                missing.append(error["loc"][0])
        if missing:
            raise RuntimeError(
                "Missing required AI configuration: " + ", ".join(str(item) for item in missing)
            ) from exc
        raise RuntimeError("Invalid AI configuration; check environment variable formats.") from exc
