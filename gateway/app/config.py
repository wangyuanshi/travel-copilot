from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="GATEWAY_", extra="ignore")

    app_name: str = "Travel AI Gateway"
    api_key: str = "demo-key"
    require_api_key: bool = False
    llm_provider: str = "mock"  # mock | openai_compat | dify
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    dify_base_url: str = ""
    dify_api_key: str = ""
    callback_timeout_seconds: float = 8.0
    owned_route_match_threshold: float = 0.58
    min_gross_margin: float = 0.18
    host: str = "0.0.0.0"
    port: int = 18766


@lru_cache
def get_settings() -> Settings:
    return Settings()
