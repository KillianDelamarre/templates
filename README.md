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

Python templates need [uv](https://docs.astral.sh/uv/) (`brew install uv`), which also installs the
right Python. Web templates need Node 24. `api`, `web-fullstack` and `saas` need Postgres or Docker.

## Scripts

[`scripts/`](scripts/README.md) has ready-to-use tools: convert, describe, compare and query data
files, move data in and out of Postgres, download from APIs, and tidy up files.

```sh
uv run scripts/profile_data.py orders.csv
```

## License

[MIT](LICENSE): use it for anything. Projects made from a template don't include the license file.
