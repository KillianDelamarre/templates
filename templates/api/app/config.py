"""Every setting the app needs, read from the environment or .env."""

from functools import lru_cache
from typing import Literal, Self

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "My App"
    database_url: str
    # Where your website runs. Links in emails point to pages there.
    app_url: str = "http://localhost:3000"

    # "log" prints emails in the terminal, "smtp" sends them.
    email_delivery: Literal["log", "smtp"] = "log"
    email_from: str = "My App <hello@example.com>"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""

    @model_validator(mode="after")
    def check_smtp(self) -> Self:
        if self.email_delivery == "smtp" and not self.smtp_host:
            raise ValueError("SMTP_HOST is required when EMAIL_DELIVERY is smtp")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]
