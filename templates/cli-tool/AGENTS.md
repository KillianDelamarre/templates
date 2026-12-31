# cli-tool

Command-line tool built with Typer.

- `cli/main.py`: the commands, their arguments and options
- `cli/count.py`: example of the work behind a command, meant to be replaced
- `cli/settings.py`: saved settings. Add new ones to `SETTINGS`
- `cli/__init__.py`: the tool's name, which must match `name` and `[project.scripts]` in `pyproject.toml`
- `.github/workflows/`: `ci.yml` runs every check on GitHub

Rules:

- Commands only read input and print output. Put the work in its own module.
- Results go to stdout and errors to stderr, through `raise fail("...")`, which exits with 1.
- A command that deletes or replaces something shows what it will do, and needs a flag to do it.

Run `./check.sh` after changes.
