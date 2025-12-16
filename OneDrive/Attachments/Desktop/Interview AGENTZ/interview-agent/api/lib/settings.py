"""
Application Settings
Environment-based configuration for the Interview Agent API
"""

import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application settings loaded from environment"""

    def __init__(self):
        # Application
        self.app_name: str = "Interview Agent API"
        self.app_version: str = "1.0.0"
        self.debug: bool = os.getenv("DEBUG", "false").lower() == "true"

        # Database
        self.database_url: str = os.getenv("DATABASE_URL", "")

        # OpenAI
        self.openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
        self.openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4")
        self.whisper_model: str = "whisper-1"

        # JWT Authentication
        self.jwt_secret: str = os.getenv("JWT_SECRET", "change-me-in-production")
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.jwt_expiration_hours: int = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))

        # CORS
        cors_env = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
        self.cors_origins: list[str] = [o.strip() for o in cors_env.split(",")]

        # Rate Limiting
        self.rate_limit_per_minute: int = 60

        # Interview Settings
        self.default_question_count: int = 10
        self.default_interview_minutes: int = 30
        self.max_question_count: int = 25


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
