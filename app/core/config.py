from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "Job Search Agent"
    environment: str = "development"
    database_url: str = f"sqlite:///{PROJECT_ROOT / 'jobs.db'}"

    api_host: str = "0.0.0.0"
    api_port: int = 8000

    cors_origins: str = "http://localhost:8501, http://localhost:4200, https://job-search-agent-production-7ec0.up.railway.app"
    scheduler_enabled: bool = False
    scheduler_interval_hours: int = 6

    request_timeout_seconds: int = 120

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


settings = Settings()