from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)


class DataPipelineSettings(BaseSettings):
    DATABASE_URL: str = "postgresql+psycopg://stokbot:stokbot@localhost:5432/stokbot"

    COLLECTOR_HEADLESS: bool = True

    STOOQ_PLATFORM_BASE_URL: str = "https://stooq.com"
    STOOQ_PLATFORM_PATH_TEMPLATE: str = "/chart/{ticker}"

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = DataPipelineSettings()