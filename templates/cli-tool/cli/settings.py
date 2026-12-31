"""Saved settings. An environment variable such as CLI_TOOL_FORMAT overrides the saved value."""

import json
import os
from pathlib import Path

import typer

from cli import APP_NAME

# Every setting: its default and the values it accepts.
SETTINGS = {
    "format": ("text", ["text", "json"]),
}


def path() -> Path:
    return Path(typer.get_app_dir(APP_NAME)) / "settings.json"


def check(name: str, value: str) -> str:
    if name not in SETTINGS:
        raise ValueError(f"no setting called {name}. Choose from: {', '.join(SETTINGS)}")
    allowed = SETTINGS[name][1]
    if value not in allowed:
        raise ValueError(f"{name} must be one of: {', '.join(allowed)}")
    return value


def saved() -> dict[str, str]:
    if not path().exists():
        return {}
    try:
        return json.loads(path().read_text("utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path()} is damaged. Fix or delete it.") from error


def load() -> dict[str, str]:
    values = {name: default for name, (default, _) in SETTINGS.items()}
    values |= {name: value for name, value in saved().items() if name in SETTINGS}
    prefix = APP_NAME.upper().replace("-", "_")
    for name in SETTINGS:
        if value := os.environ.get(f"{prefix}_{name.upper()}"):
            values[name] = value
    return {name: check(name, value) for name, value in values.items()}


def save(name: str, value: str) -> None:
    values = {**saved(), name: check(name, value)}
    path().parent.mkdir(parents=True, exist_ok=True)
    path().write_text(json.dumps(values, indent=2) + "\n", "utf-8")
