"""Settings, read from the environment. On the server they come from /etc/<name>.env."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    interval_seconds: float = Field(default=60, gt=0)
    disk_path: Path = Path("/")
    disk_limit_percent: float = Field(default=90, gt=0, le=100)
