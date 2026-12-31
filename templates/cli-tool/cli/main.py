"""The commands. Keep the work itself in other modules, so it can be tested and reused."""

import json
from enum import StrEnum
from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer

from cli import APP_NAME, settings
from cli.count import count_text

app = typer.Typer(no_args_is_help=True, help="Describe your tool here.")
config = typer.Typer(no_args_is_help=True, help="See and change saved settings.")
app.add_typer(config, name="config")


class Format(StrEnum):
    text = "text"
    json = "json"


def fail(message: str) -> typer.Exit:
    """Use as `raise fail("...")`. Errors go to stderr, so they don't mix with piped output."""
    typer.secho(f"Error: {message}", fg="red", err=True)
    return typer.Exit(1)


def show_version(wanted: bool) -> None:
    if wanted:
        typer.echo(f"{APP_NAME} {version(APP_NAME)}")
        raise typer.Exit


@app.callback()
def main(
    _: Annotated[
        bool, typer.Option("--version", callback=show_version, is_eager=True, help="Show version.")
    ] = False,
) -> None:
    pass


@app.command()
def count(
    file: Annotated[Path, typer.Argument(help="File to read, or - for piped input.")],
    output: Annotated[
        Format | None, typer.Option("--format", help="Defaults to the saved setting.")
    ] = None,
) -> None:
    """Count lines, words and characters. An example to replace."""
    try:
        text = (
            typer.get_text_stream("stdin").read() if str(file) == "-" else file.read_text("utf-8")
        )
        chosen = output or Format(settings.load()["format"])
    except OSError as error:
        raise fail(f"can't read {file}: {error.strerror}") from error
    except UnicodeDecodeError as error:
        raise fail(f"{file} isn't a text file") from error
    except ValueError as error:
        raise fail(str(error)) from error

    counts = count_text(text)
    if chosen is Format.json:
        typer.echo(json.dumps(counts))
    else:
        for name, value in counts.items():
            typer.echo(f"{name}: {value:,}")


@config.command("show")
def config_show() -> None:
    """Show every setting and where they're saved."""
    try:
        values = settings.load()
    except ValueError as error:
        raise fail(str(error)) from error
    typer.echo(f"# {settings.path()}")
    for name, value in values.items():
        typer.echo(f"{name} = {value}")


@config.command("set")
def config_set(name: str, value: str) -> None:
    """Save a setting."""
    try:
        settings.save(name, value)
    except ValueError as error:
        raise fail(str(error)) from error
    typer.echo(f"Saved {name} = {value}")


if __name__ == "__main__":
    app()
