from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "The Lost & Found Detective"
    APP_ENV: str = "development"
    APP_SECRET_KEY: str = "dev-detective-secret-key-please-change-in-production-32chars"
    VERIFICATION_ENCRYPTION_KEY: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Gemini AI Configuration (centralized)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    GEMINI_TIMEOUT_SECONDS: int = 25
    GEMINI_MAX_RETRIES: int = 2

    # Database & Storage ("sqlite" default, "supabase", or "firestore")
    DATABASE_BACKEND: str = "sqlite"
    SQLITE_DB_PATH: str = str(BASE_DIR / "data" / "detective.db")
    LOCAL_UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_UPLOAD_SIZE_BYTES: int = 5 * 1024 * 1024  # 5 MB
    MAX_IMAGES_PER_REPORT: int = 5

    # Supabase (Optional)
    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""

    # Firebase (Optional)
    FIREBASE_PROJECT_ID: str = ""
    FIREBASE_SERVICE_ACCOUNT_PATH: str = ""
    FIREBASE_STORAGE_BUCKET: str = ""

    # Configurable Smart Matching Agent Weights (sum = 100)
    WEIGHT_VISUAL: float = 30.0
    WEIGHT_DESCRIPTION: float = 25.0
    WEIGHT_FEATURES: float = 20.0
    WEIGHT_LOCATION: float = 10.0
    WEIGHT_TIME: float = 10.0
    WEIGHT_CATEGORY: float = 5.0

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def has_gemini_key(self) -> bool:
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY.strip())

    @property
    def matching_weights(self) -> dict:
        raw = {
            "visual_similarity": self.WEIGHT_VISUAL,
            "description_similarity": self.WEIGHT_DESCRIPTION,
            "distinguishing_features": self.WEIGHT_FEATURES,
            "location_compatibility": self.WEIGHT_LOCATION,
            "time_compatibility": self.WEIGHT_TIME,
            "category_compatibility": self.WEIGHT_CATEGORY,
        }
        total = sum(raw.values()) or 100.0
        return {k: round((v / total) * 100.0, 2) for k, v in raw.items()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
