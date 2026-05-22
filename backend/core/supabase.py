from supabase import create_client, Client
from backend.core.config import get_settings
from functools import lru_cache


@lru_cache()
def get_supabase() -> Client:
    settings = get_settings()
    return create_client(settings.supabase_url, settings.supabase_service_key)


def get_db() -> Client:
    """Dependency injection helper for FastAPI routes."""
    return get_supabase()
