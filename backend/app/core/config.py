from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "KwanzaFlow API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./kwanzaflow.db"
    secret_key: str = "development-only-change-before-deploy"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
