# My App

A command-line tool. You need [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run cli-tool --help
uv run cli-tool count README.md
```

To use it from any folder without `uv run`, install it with `uv tool install --editable .`. Changes
to the code then take effect straight away. Remove it with `uv tool uninstall cli-tool`.

`./check.sh` runs every check.
