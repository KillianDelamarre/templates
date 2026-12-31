import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from cli import APP_NAME, settings
from cli.main import app

runner = CliRunner()


@pytest.fixture(autouse=True)
def settings_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Keeps tests away from your real settings."""
    path = tmp_path / "settings" / "settings.json"
    monkeypatch.setattr(settings, "path", lambda: path)
    return path


@pytest.fixture
def file(tmp_path: Path) -> Path:
    path = tmp_path / "text.txt"
    path.write_text("one two\nthree\n")
    return path


def test_count_a_file(file: Path) -> None:
    result = runner.invoke(app, ["count", str(file)])
    assert result.exit_code == 0
    assert result.output == "lines: 2\nwords: 3\ncharacters: 14\n"


def test_count_piped_input_as_json() -> None:
    result = runner.invoke(app, ["count", "-", "--format", "json"], input="a b")
    assert json.loads(result.output) == {"lines": 1, "words": 2, "characters": 3}


def test_problems_with_the_file_are_explained(tmp_path: Path) -> None:
    result = runner.invoke(app, ["count", str(tmp_path / "missing.txt")])
    assert result.exit_code == 1
    assert "can't read" in result.stderr

    (tmp_path / "image.png").write_bytes(b"\xff\xfe\x00")
    result = runner.invoke(app, ["count", str(tmp_path / "image.png")])
    assert result.exit_code == 1
    assert "isn't a text file" in result.stderr


def test_option_beats_environment_beats_saved_setting(
    file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def is_json(*args: str) -> bool:
        return runner.invoke(app, ["count", str(file), *args]).output.startswith("{")

    assert not is_json()
    assert runner.invoke(app, ["config", "set", "format", "json"]).exit_code == 0
    assert is_json()
    monkeypatch.setenv(f"{APP_NAME.upper().replace('-', '_')}_FORMAT", "text")
    assert not is_json()
    assert is_json("--format", "json")


def test_bad_settings_are_rejected(settings_file: Path) -> None:
    for args in (["format", "xml"], ["colour", "red"]):
        assert runner.invoke(app, ["config", "set", *args]).exit_code == 1
    assert not settings_file.exists()

    settings_file.parent.mkdir()
    settings_file.write_text("{oops")
    result = runner.invoke(app, ["config", "show"])
    assert result.exit_code == 1
    assert "damaged" in result.stderr


def test_version() -> None:
    assert runner.invoke(app, ["--version"]).output.startswith(f"{APP_NAME} ")
