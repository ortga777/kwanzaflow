
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "KwanzaFlow API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./kwanzaflow.db"
    secret_key: str = "development-only-change-before-deploy"
    environment: str = "development"
    access_token_expire_minutes: int = 30

    # Separar vários endereços por vírgula no ficheiro .env
    cors_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @model_validator(mode="after")
    def validate_production_security(self):
        if self.environment.lower() == "production":
            if (
                self.secret_key == "development-only-change-before-deploy"
                or len(self.secret_key) < 32
            ):
                raise ValueError(
                    "Em produção, SECRET_KEY deve ter pelo menos 32 caracteres "
                    "e não pode usar a chave de desenvolvimento."
                )
        return self


settings = Settings()
