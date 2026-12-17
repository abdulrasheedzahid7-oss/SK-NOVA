from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "SK NOVA"
    environment: str = "development"
    database_url: str = "sqlite:///./sk_ai.db"
    auth_required: bool = False
    model_base_url: str = "http://127.0.0.1:8080/v1"
    model_api_key: str = ""
    model_name: str = "sk-nova"
    model_timeout_seconds: float = 120
    max_input_chars: int = 24000
    access_token_ttl_hours: int = 24
    cors_origins: str = "http://127.0.0.1:8000,http://localhost:8000"
    nova_providers_json: str = "[]"
    nova_max_parallel: int = 3
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self):
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

settings = Settings()
