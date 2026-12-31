import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from cli import APP_NAME
from cli.main import app

runner = CliRunner()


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


def test_version() -> None:
    assert runner.invoke(app, ["--version"]).output.startswith(f"{APP_NAME} ")
