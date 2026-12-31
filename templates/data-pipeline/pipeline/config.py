"""Settings, read from the environment or .env. The defaults work without either."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    warehouse_path: Path = ROOT / "data" / "warehouse.duckdb"
    export_dir: Path = ROOT / "data" / "exports"
