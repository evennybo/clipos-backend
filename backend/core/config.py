from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Supabase
    supabase_url: str
    supabase_service_key: str
    supabase_jwt_secret: str
    supabase_storage_bucket: str = "clips"

    # APIs
    anthropic_api_key: str
    assemblyai_api_key: str

    # Redis
    redis_url: str

    # App
    frontend_url: str = "http://localhost:3000"
    environment: str = "development"

    # Limits
    max_audio_duration_seconds: int = 7200
    free_tier_clips_per_month: int = 10
    creator_tier_clips_per_month: int = 100
    pro_tier_clips_per_month: int = 500

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
