from pydantic import AnyHttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AETHER_", hide_input_in_errors=True)

    database_url: SecretStr
    redis_url: SecretStr
    gateway_url: AnyHttpUrl
    gateway_key: SecretStr

    oidc_issuer: AnyHttpUrl | None = None
    oidc_jwks_url: AnyHttpUrl | None = None
    oidc_audience: str = "aether-api"

    ollama_model: str | None = None
