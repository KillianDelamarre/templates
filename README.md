# Project templates

Working starting points for new projects. Copy one, then build only what's unique to your idea.
None of them use an AI service, so they cost no tokens to run.

**Backend and data** (Python)

| Template | Stack | Use it for |
|---|---|---|
| `api` | FastAPI, Postgres, accounts, roles, API keys | Backends and services |
| `data-pipeline` | dbt, DuckDB, Polars | Collecting, cleaning and testing data |
| `data-analysis` | DuckDB, marimo, Streamlit | Exploring data and building dashboards |
| `ml-project` | scikit-learn, Polars | Training, checking and using prediction models |
| `cli-tool` | Typer | Command-line tools with commands and options |

**Systems and devices**

| Template | Stack | Use it for |
|---|---|---|
| `linux-service` | Python, systemd | Programs that run in the background on a server or Raspberry Pi, always or on a schedule |
| `systems-tool` | Rust | Fast command-line programs that ship as a single file |
| `embedded` | C++, ESP32, PlatformIO | Sensors, gadgets and other devices |

**Web apps** (TypeScript)

| Template | Stack | Use it for |
|---|---|---|
| `web-basic` | React, Vite | Small tools and prototypes: no accounts, no server |
| `web-fullstack` | Next.js, Postgres, login, password reset | Apps with accounts and saved data |
| `saas` | `web-fullstack` plus Stripe subscriptions | Anything you want to charge for |

## Start a project

```sh
./new-project.sh api my-idea
```

This creates `../my-idea` with its own git repository. Open it and follow its README.

What each one needs on your computer. Everything else downloads by itself.

| Templates | Install first |
|---|---|
| Python ones and `embedded` | [uv](https://docs.astral.sh/uv/) (`brew install uv`), which also installs the right Python |
| Web ones | Node 24 |
| `systems-tool` | [Rust](https://rustup.rs) |
| `api`, `web-fullstack`, `saas` | Postgres or Docker as well |
| `embedded`, `systems-tool` | A C compiler as well (on a Mac: `xcode-select --install`) |

## Scripts

[`scripts/`](scripts/README.md) has ready-to-use tools: convert, describe, compare and query data
files, move data in and out of Postgres, download from APIs, and tidy up files.

```sh
uv run scripts/profile_data.py orders.csv
```

## License

[MIT](LICENSE): use it for anything. Projects made from a template don't include the license file.
