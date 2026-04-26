from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    secret_key: str
    database_url: str = "sqlite:////data/budget.db"
    session_expiry_hours: int = 24
    env: str = "development"
    initial_chris_password: str | None = None
    initial_jif_password: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="BUDGET_APP_",
        extra="ignore",
    )


settings = Settings()
